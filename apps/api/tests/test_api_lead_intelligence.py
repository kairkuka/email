"""
Tests for Task 8: region-aware scoring, lead draft generation, preview, and detail.

Coverage:
  - score endpoint enriches fit_reason with campaign region
  - score preserves fit_score
  - score on lead with no region keeps base fit_reason
  - score idempotency: re-scoring doesn't double-append
  - score returns 404 for unknown lead
  - batch score updates multiple leads
  - batch score skips missing lead IDs
  - batch score with empty list
  - generate-draft creates a Draft row with correct fields
  - generated draft uses region playbook content
  - generate-draft fallback when no playbook exists
  - multiple drafts allowed for same lead (V1 rule)
  - generate-draft returns 404 for unknown lead
  - draft-preview returns content without persisting
  - lead detail: counts, region_key, refs
  - lead detail: latest_next_action when classified inbound reply exists
  - lead detail: no latest_next_action without classified replies
  - event log entries written for lifecycle events
"""
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.api.v1.deps import get_draft_generator, get_mail_provider
from app.main import app
from app.services.mail_providers.base import SendResult

CAMPAIGNS = "/api/v1/campaigns"
INVESTORS = "/api/v1/investors"
LEADS = "/api/v1/leads"
PLAYBOOKS = "/api/v1/region-playbooks"
DRAFTS = "/api/v1/drafts"

_LI_INVESTOR_EMAIL = "li-test@lead-intel.internal"

# ------------------------------------------------------------------
# DB session helper (same pattern as test_api_region_playbooks.py)
# ------------------------------------------------------------------


def _test_db():
    from app.db.session import get_db
    from app.main import app as _app

    override_fn = _app.dependency_overrides.get(get_db, get_db)
    return next(override_fn())


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------


def _make_campaign(client: TestClient, region: str | None = None) -> str:
    payload: dict = {"name": f"LI Campaign ({region or 'no-region'})", "status": "active"}
    if region:
        payload["region"] = region
    r = client.post(CAMPAIGNS, json=payload)
    assert r.status_code == 201
    return r.json()["id"]


def _make_investor(client: TestClient) -> str:
    r = client.post(
        INVESTORS,
        json={
            "investor_name": "LI Test Fund",
            "person_name": "Ada Intel",
            "contact_email": _LI_INVESTOR_EMAIL,
        },
    )
    assert r.status_code == 201
    return r.json()["id"]


def _make_lead(
    client: TestClient,
    campaign_id: str,
    investor_id: str,
    fit_reason: str | None = None,
    fit_score: float | None = None,
) -> str:
    payload: dict = {"campaign_id": campaign_id, "investor_id": investor_id}
    if fit_reason is not None:
        payload["fit_reason"] = fit_reason
    if fit_score is not None:
        payload["fit_score"] = fit_score
    r = client.post(LEADS, json=payload)
    assert r.status_code == 201
    return r.json()["id"]


def _make_playbook(
    client: TestClient,
    region_key: str,
    proof_points: list[str] | None = None,
    cta_style: str | None = None,
) -> str:
    # Deactivate any existing active playbook for this region first
    existing = client.get(f"{PLAYBOOKS}?region_key={region_key}&is_active=true")
    for item in existing.json()["items"]:
        client.delete(f"{PLAYBOOKS}/{item['id']}")

    payload: dict = {
        "region_key": region_key,
        "display_name": f"{region_key} LI Test",
        "proof_points": proof_points or [f"{region_key} proof A", f"{region_key} proof B"],
        "cta_style": cta_style or f"CTA for {region_key}.",
        "opening_style": f"Opening for {region_key}.",
        "is_active": True,
    }
    r = client.post(PLAYBOOKS, json=payload)
    assert r.status_code == 201
    return r.json()["id"]


def _insert_inbound_message(lead_id: str, classification: str) -> None:
    """Directly insert an inbound Message into the test DB for counting/next-action tests."""
    from app.models.message import Message

    db = _test_db()
    try:
        msg = Message(
            lead_id=lead_id,
            provider="test",
            direction="inbound",
            from_email="investor@test.com",
            classification=classification,
        )
        db.add(msg)
        db.commit()
    finally:
        db.close()


def _delete_drafts_for_lead(lead_id: str) -> None:
    """Delete all drafts for a lead so the lead itself can be deleted."""
    from app.models.draft import Draft

    db = _test_db()
    try:
        db.query(Draft).filter(Draft.lead_id == lead_id).delete()
        db.commit()
    finally:
        db.close()


def _delete_messages_for_lead(lead_id: str) -> None:
    """Delete all messages for a lead so the lead itself can be deleted."""
    from app.models.message import Message

    db = _test_db()
    try:
        db.query(Message).filter(Message.lead_id == lead_id).delete()
        db.commit()
    finally:
        db.close()


# ------------------------------------------------------------------
# Module-scoped fixtures
# ------------------------------------------------------------------


@pytest.fixture(scope="module")
def investor_id(client: TestClient) -> str:  # type: ignore[return]
    iid = _make_investor(client)
    yield iid


# ------------------------------------------------------------------
# Scoring tests
# ------------------------------------------------------------------


def test_score_lead_enriches_fit_reason_with_region(
    client: TestClient, investor_id: str
) -> None:
    cid = _make_campaign(client, region="US")
    lid = _make_lead(client, cid, investor_id, fit_reason="Strong team")

    r = client.post(f"{LEADS}/{lid}/score")
    assert r.status_code == 200
    data = r.json()
    assert "Strong team" in data["fit_reason"]
    assert "US" in data["fit_reason"]
    assert any(
        kw in data["fit_reason"].lower() for kw in ["market", "growth", "differentiation"]
    )

    _delete_drafts_for_lead(lid)
    _delete_messages_for_lead(lid)
    client.delete(f"{LEADS}/{lid}")
    client.delete(f"{CAMPAIGNS}/{cid}")


def test_score_lead_preserves_fit_score(client: TestClient, investor_id: str) -> None:
    cid = _make_campaign(client, region="Europe")
    lid = _make_lead(client, cid, investor_id, fit_score=0.85, fit_reason="Good compliance")

    r = client.post(f"{LEADS}/{lid}/score")
    assert r.status_code == 200
    assert r.json()["fit_score"] == pytest.approx(0.85)

    client.delete(f"{LEADS}/{lid}")
    client.delete(f"{CAMPAIGNS}/{cid}")


def test_score_lead_no_region_returns_base_reason(client: TestClient, investor_id: str) -> None:
    cid = _make_campaign(client, region=None)
    lid = _make_lead(client, cid, investor_id, fit_reason="Baseline reason")

    r = client.post(f"{LEADS}/{lid}/score")
    assert r.status_code == 200
    # No region context appended
    assert r.json()["fit_reason"] == "Baseline reason"

    client.delete(f"{LEADS}/{lid}")
    client.delete(f"{CAMPAIGNS}/{cid}")


def test_score_lead_with_no_base_reason(client: TestClient, investor_id: str) -> None:
    cid = _make_campaign(client, region="MENA")
    lid = _make_lead(client, cid, investor_id)

    r = client.post(f"{LEADS}/{lid}/score")
    assert r.status_code == 200
    reason = r.json()["fit_reason"]
    assert reason is not None and "MENA" in reason

    client.delete(f"{LEADS}/{lid}")
    client.delete(f"{CAMPAIGNS}/{cid}")


def test_score_lead_idempotent(client: TestClient, investor_id: str) -> None:
    cid = _make_campaign(client, region="US")
    lid = _make_lead(client, cid, investor_id, fit_reason="Base reason")

    r1 = client.post(f"{LEADS}/{lid}/score")
    reason_after_first = r1.json()["fit_reason"]
    r2 = client.post(f"{LEADS}/{lid}/score")
    reason_after_second = r2.json()["fit_reason"]

    # Re-scoring should not duplicate the region context
    assert reason_after_first == reason_after_second

    client.delete(f"{LEADS}/{lid}")
    client.delete(f"{CAMPAIGNS}/{cid}")


def test_score_lead_404_for_unknown(client: TestClient) -> None:
    r = client.post(f"{LEADS}/does-not-exist/score")
    assert r.status_code == 404


# ------------------------------------------------------------------
# Batch scoring tests
# ------------------------------------------------------------------


def test_batch_score_updates_multiple_leads(client: TestClient, investor_id: str) -> None:
    cid = _make_campaign(client, region="Southeast Asia")
    lid1 = _make_lead(client, cid, investor_id, fit_reason="Lead 1")
    lid2 = _make_lead(client, cid, investor_id, fit_reason="Lead 2")

    r = client.post(f"{LEADS}/score-batch", json={"lead_ids": [lid1, lid2]})
    assert r.status_code == 200
    data = r.json()
    assert data["requested_count"] == 2
    assert data["updated_count"] == 2
    assert data["skipped_count"] == 0

    # Verify enrichment happened
    r1 = client.get(f"{LEADS}/{lid1}")
    assert "Southeast Asia" in r1.json()["fit_reason"]

    client.delete(f"{LEADS}/{lid1}")
    client.delete(f"{LEADS}/{lid2}")
    client.delete(f"{CAMPAIGNS}/{cid}")


def test_batch_score_skips_missing_ids(client: TestClient, investor_id: str) -> None:
    cid = _make_campaign(client, region="Central Asia")
    lid = _make_lead(client, cid, investor_id, fit_reason="Valid lead")

    r = client.post(
        f"{LEADS}/score-batch",
        json={"lead_ids": [lid, "ghost-id-1", "ghost-id-2"]},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["requested_count"] == 3
    assert data["updated_count"] == 1
    assert data["skipped_count"] == 2

    client.delete(f"{LEADS}/{lid}")
    client.delete(f"{CAMPAIGNS}/{cid}")


def test_batch_score_empty_list(client: TestClient) -> None:
    r = client.post(f"{LEADS}/score-batch", json={"lead_ids": []})
    assert r.status_code == 200
    data = r.json()
    assert data["requested_count"] == 0
    assert data["updated_count"] == 0
    assert data["skipped_count"] == 0


# ------------------------------------------------------------------
# Generate-draft tests
# ------------------------------------------------------------------


def test_generate_draft_creates_draft_row(client: TestClient, investor_id: str) -> None:
    cid = _make_campaign(client, region=None)
    lid = _make_lead(client, cid, investor_id)

    r = client.post(f"{LEADS}/{lid}/generate-draft")
    assert r.status_code == 201
    draft = r.json()
    assert draft["lead_id"] == lid
    assert draft["approval_status"] == "pending"
    assert draft["variant"] == "initial_outreach"
    assert draft["subject"] is not None
    assert draft["body"] is not None

    # Confirm it persists — GET the draft
    r2 = client.get(f"{DRAFTS}/{draft['id']}")
    assert r2.status_code == 200
    assert r2.json()["id"] == draft["id"]

    client.delete(f"{DRAFTS}/{draft['id']}")
    client.delete(f"{LEADS}/{lid}")
    client.delete(f"{CAMPAIGNS}/{cid}")


def test_generate_draft_uses_region_playbook(client: TestClient, investor_id: str) -> None:
    pb_id = _make_playbook(
        client,
        "MENA",
        proof_points=["institutional partnerships", "regional traction"],
        cta_style="Request a call at your convenience.",
    )
    cid = _make_campaign(client, region="MENA")
    lid = _make_lead(client, cid, investor_id)

    r = client.post(f"{LEADS}/{lid}/generate-draft")
    assert r.status_code == 201
    draft = r.json()
    # Body should contain MENA-specific proof points
    assert any(
        kw in draft["body"] for kw in ["institutional partnerships", "regional traction"]
    ), f"Expected MENA content in body: {draft['body']}"

    client.delete(f"{DRAFTS}/{draft['id']}")
    client.delete(f"{PLAYBOOKS}/{pb_id}")
    client.delete(f"{LEADS}/{lid}")
    client.delete(f"{CAMPAIGNS}/{cid}")


def test_generate_draft_fallback_no_playbook(client: TestClient, investor_id: str) -> None:
    # Deactivate all US playbooks
    existing = client.get(f"{PLAYBOOKS}?region_key=US&is_active=true")
    deactivated = []
    for item in existing.json()["items"]:
        client.patch(f"{PLAYBOOKS}/{item['id']}", json={"is_active": False})
        deactivated.append(item["id"])

    cid = _make_campaign(client, region="US")
    lid = _make_lead(client, cid, investor_id)

    r = client.post(f"{LEADS}/{lid}/generate-draft")
    assert r.status_code == 201
    draft = r.json()
    # Should still get a valid draft via neutral fallback
    assert draft["subject"] is not None
    assert draft["body"] is not None
    # Fallback body contains generic text
    assert "investment opportunity" in draft["body"].lower()

    client.delete(f"{DRAFTS}/{draft['id']}")
    client.delete(f"{LEADS}/{lid}")
    client.delete(f"{CAMPAIGNS}/{cid}")
    # Re-activate playbooks
    for pid in deactivated:
        client.patch(f"{PLAYBOOKS}/{pid}", json={"is_active": True})


def test_generate_draft_allows_multiple_drafts(client: TestClient, investor_id: str) -> None:
    """V1 rule: multiple pending drafts are allowed for the same lead."""
    cid = _make_campaign(client, region=None)
    lid = _make_lead(client, cid, investor_id)

    r1 = client.post(f"{LEADS}/{lid}/generate-draft")
    r2 = client.post(f"{LEADS}/{lid}/generate-draft")
    assert r1.status_code == 201
    assert r2.status_code == 201
    assert r1.json()["id"] != r2.json()["id"]

    # Both drafts exist in the list
    drafts_r = client.get(f"{DRAFTS}?lead_id={lid}")
    draft_ids = [d["id"] for d in drafts_r.json()["items"]]
    assert r1.json()["id"] in draft_ids
    assert r2.json()["id"] in draft_ids

    client.delete(f"{DRAFTS}/{r1.json()['id']}")
    client.delete(f"{DRAFTS}/{r2.json()['id']}")
    client.delete(f"{LEADS}/{lid}")
    client.delete(f"{CAMPAIGNS}/{cid}")


def test_generate_draft_404_for_unknown_lead(client: TestClient) -> None:
    r = client.post(f"{LEADS}/ghost-lead/generate-draft")
    assert r.status_code == 404


# ------------------------------------------------------------------
# Draft preview tests
# ------------------------------------------------------------------


def test_draft_preview_returns_content(client: TestClient, investor_id: str) -> None:
    pb_id = _make_playbook(
        client,
        "Europe",
        proof_points=["GDPR compliance", "enterprise customers"],
        cta_style="Request a structured overview.",
    )
    cid = _make_campaign(client, region="Europe")
    lid = _make_lead(client, cid, investor_id)

    r = client.get(f"{LEADS}/{lid}/draft-preview")
    assert r.status_code == 200
    data = r.json()
    assert data["subject"] is not None
    assert data["body"] is not None
    assert data["region_key"] == "Europe"
    assert data["playbook_id"] == pb_id

    client.delete(f"{PLAYBOOKS}/{pb_id}")
    client.delete(f"{LEADS}/{lid}")
    client.delete(f"{CAMPAIGNS}/{cid}")


def test_draft_preview_does_not_persist(client: TestClient, investor_id: str) -> None:
    cid = _make_campaign(client, region=None)
    lid = _make_lead(client, cid, investor_id)

    # Get draft count before
    before = client.get(f"{DRAFTS}?lead_id={lid}").json()["total"]

    client.get(f"{LEADS}/{lid}/draft-preview")

    # Draft count unchanged
    after = client.get(f"{DRAFTS}?lead_id={lid}").json()["total"]
    assert after == before

    client.delete(f"{LEADS}/{lid}")
    client.delete(f"{CAMPAIGNS}/{cid}")


def test_draft_preview_fallback_without_playbook(client: TestClient, investor_id: str) -> None:
    # Use a campaign with no region
    cid = _make_campaign(client, region=None)
    lid = _make_lead(client, cid, investor_id)

    r = client.get(f"{LEADS}/{lid}/draft-preview")
    assert r.status_code == 200
    data = r.json()
    assert data["playbook_id"] is None
    assert data["body"] is not None

    client.delete(f"{LEADS}/{lid}")
    client.delete(f"{CAMPAIGNS}/{cid}")


def test_draft_preview_404_for_unknown_lead(client: TestClient) -> None:
    r = client.get(f"{LEADS}/ghost-lead/draft-preview")
    assert r.status_code == 404


# ------------------------------------------------------------------
# Lead detail tests
# ------------------------------------------------------------------


def test_lead_detail_basic_fields(client: TestClient, investor_id: str) -> None:
    cid = _make_campaign(client, region="US")
    lid = _make_lead(client, cid, investor_id, fit_score=0.75, fit_reason="Good fit")

    r = client.get(f"{LEADS}/{lid}/detail")
    assert r.status_code == 200
    data = r.json()
    assert data["id"] == lid
    assert data["region_key"] == "US"
    assert data["fit_score"] == pytest.approx(0.75)
    assert data["fit_reason"] == "Good fit"
    assert data["campaign"] is not None
    assert data["investor"] is not None
    assert data["draft_count"] == 0
    assert data["outbound_count"] == 0
    assert data["inbound_count"] == 0
    assert data["active_sequence_state_id"] is None
    assert data["latest_next_action"] is None

    client.delete(f"{LEADS}/{lid}")
    client.delete(f"{CAMPAIGNS}/{cid}")


def test_lead_detail_draft_count(client: TestClient, investor_id: str) -> None:
    cid = _make_campaign(client, region=None)
    lid = _make_lead(client, cid, investor_id)

    # Generate two drafts
    d1 = client.post(f"{LEADS}/{lid}/generate-draft").json()["id"]
    d2 = client.post(f"{LEADS}/{lid}/generate-draft").json()["id"]

    r = client.get(f"{LEADS}/{lid}/detail")
    assert r.status_code == 200
    assert r.json()["draft_count"] == 2

    client.delete(f"{DRAFTS}/{d1}")
    client.delete(f"{DRAFTS}/{d2}")
    client.delete(f"{LEADS}/{lid}")
    client.delete(f"{CAMPAIGNS}/{cid}")


def test_lead_detail_message_counts(client: TestClient, investor_id: str) -> None:
    cid = _make_campaign(client, region=None)
    lid = _make_lead(client, cid, investor_id)

    _insert_inbound_message(lid, "interested")
    _insert_inbound_message(lid, "maybe_later")

    r = client.get(f"{LEADS}/{lid}/detail")
    assert r.status_code == 200
    data = r.json()
    assert data["inbound_count"] == 2
    assert data["outbound_count"] == 0

    _delete_messages_for_lead(lid)
    client.delete(f"{LEADS}/{lid}")
    client.delete(f"{CAMPAIGNS}/{cid}")


def test_lead_detail_latest_next_action_interested(
    client: TestClient, investor_id: str
) -> None:
    cid = _make_campaign(client, region=None)
    lid = _make_lead(client, cid, investor_id)

    _insert_inbound_message(lid, "interested")

    r = client.get(f"{LEADS}/{lid}/detail")
    assert r.status_code == 200
    na = r.json()["latest_next_action"]
    assert na is not None
    assert na["action_type"] == "schedule_meeting"
    assert na["suggested_status"] == "replied"

    _delete_messages_for_lead(lid)
    client.delete(f"{LEADS}/{lid}")
    client.delete(f"{CAMPAIGNS}/{cid}")


def test_lead_detail_latest_next_action_pass(
    client: TestClient, investor_id: str
) -> None:
    cid = _make_campaign(client, region=None)
    lid = _make_lead(client, cid, investor_id)

    _insert_inbound_message(lid, "pass")

    r = client.get(f"{LEADS}/{lid}/detail")
    assert r.status_code == 200
    na = r.json()["latest_next_action"]
    assert na is not None
    assert na["action_type"] == "close_lead"
    assert na["suggested_status"] == "rejected"

    _delete_messages_for_lead(lid)
    client.delete(f"{LEADS}/{lid}")
    client.delete(f"{CAMPAIGNS}/{cid}")


def test_lead_detail_no_next_action_without_replies(
    client: TestClient, investor_id: str
) -> None:
    cid = _make_campaign(client, region=None)
    lid = _make_lead(client, cid, investor_id)

    r = client.get(f"{LEADS}/{lid}/detail")
    assert r.status_code == 200
    assert r.json()["latest_next_action"] is None

    client.delete(f"{LEADS}/{lid}")
    client.delete(f"{CAMPAIGNS}/{cid}")


def test_lead_detail_404_for_unknown(client: TestClient) -> None:
    r = client.get(f"{LEADS}/ghost-lead/detail")
    assert r.status_code == 404


# ------------------------------------------------------------------
# Event log tests
# ------------------------------------------------------------------


def test_event_log_score_written(client: TestClient, investor_id: str) -> None:
    from app.models.event_log import EventLog

    cid = _make_campaign(client, region="MENA")
    lid = _make_lead(client, cid, investor_id)

    client.post(f"{LEADS}/{lid}/score")

    db = _test_db()
    try:
        logs = (
            db.query(EventLog)
            .filter(EventLog.entity_id == lid, EventLog.action == "lead.scored")
            .all()
        )
        assert len(logs) >= 1
        assert logs[0].payload_json["region_key"] == "MENA"
    finally:
        db.close()

    client.delete(f"{LEADS}/{lid}")
    client.delete(f"{CAMPAIGNS}/{cid}")


def test_event_log_generate_draft_written(client: TestClient, investor_id: str) -> None:
    from app.models.event_log import EventLog

    cid = _make_campaign(client, region=None)
    lid = _make_lead(client, cid, investor_id)

    r = client.post(f"{LEADS}/{lid}/generate-draft")
    draft_id = r.json()["id"]

    db = _test_db()
    try:
        logs = (
            db.query(EventLog)
            .filter(EventLog.entity_id == draft_id, EventLog.action == "draft.generated")
            .all()
        )
        assert len(logs) == 1
        assert logs[0].payload_json["lead_id"] == lid
    finally:
        db.close()

    client.delete(f"{DRAFTS}/{draft_id}")
    client.delete(f"{LEADS}/{lid}")
    client.delete(f"{CAMPAIGNS}/{cid}")


def test_event_log_draft_preview_written(client: TestClient, investor_id: str) -> None:
    from app.models.event_log import EventLog

    cid = _make_campaign(client, region=None)
    lid = _make_lead(client, cid, investor_id)

    client.get(f"{LEADS}/{lid}/draft-preview")

    db = _test_db()
    try:
        logs = (
            db.query(EventLog)
            .filter(
                EventLog.entity_id == lid,
                EventLog.action == "lead.draft_preview_generated",
            )
            .all()
        )
        assert len(logs) >= 1
    finally:
        db.close()

    client.delete(f"{LEADS}/{lid}")
    client.delete(f"{CAMPAIGNS}/{cid}")
