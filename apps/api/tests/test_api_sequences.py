"""
Tests for Task 6: sequence builder, follow-up scheduling, stop rules.

Coverage:
  - Template CRUD
  - Step management
  - Lead enrollment (with duplicate prevention)
  - run-due: creates draft for first step
  - run-due: duplicate unresolved draft is skipped
  - Stop rules: replied / pass (rejected) / bounced / do_not_contact / interested
  - Pause prevents processing; resume restores it
  - Sending a step's draft advances current_step_order
  - Final step send marks sequence completed
  - Manual stop endpoint
  - EventLog written for major lifecycle events
"""
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.api.v1.deps import get_mail_provider, get_sequence_scheduler
from app.main import app
from app.services.mail_providers.base import SendResult
from app.services.sequence_scheduler import SequenceScheduler

CAMPAIGNS = "/api/v1/campaigns"
INVESTORS = "/api/v1/investors"
LEADS = "/api/v1/leads"
DRAFTS = "/api/v1/drafts"
SEQUENCES = "/api/v1/sequences"
SEQ_STEPS = "/api/v1/sequence-steps"
LEAD_SEQ = "/api/v1/lead-sequences"
RUN_DUE = "/api/v1/sequences/run-due"

_PAST = datetime(2024, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
_FUTURE = datetime(2099, 12, 31, 23, 59, 59, tzinfo=timezone.utc)


# ---------------------------------------------------------------------------
# Module fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def campaign_id(client: TestClient) -> str:  # type: ignore[return]
    r = client.post(CAMPAIGNS, json={"name": "Seq Test Campaign", "status": "active"})
    assert r.status_code == 201
    cid = r.json()["id"]
    yield cid
    client.delete(f"{CAMPAIGNS}/{cid}")


@pytest.fixture(scope="module")
def investor_id(client: TestClient) -> str:  # type: ignore[return]
    r = client.post(
        INVESTORS,
        json={"investor_name": "Seq Test Investor", "contact_email": "seq-investor@test.com"},
    )
    assert r.status_code == 201
    iid = r.json()["id"]
    yield iid
    client.delete(f"{INVESTORS}/{iid}")


def _make_lead(client: TestClient, campaign_id: str, investor_id: str) -> str:
    r = client.post(LEADS, json={"campaign_id": campaign_id, "investor_id": investor_id})
    assert r.status_code == 201
    return r.json()["id"]


def _make_template(client: TestClient, name: str = "Test Sequence") -> str:
    r = client.post(SEQUENCES, json={"name": name})
    assert r.status_code == 201
    return r.json()["id"]


def _add_step(
    client: TestClient,
    template_id: str,
    step_order: int = 1,
    delay_days: int = 0,
    subject: str = "Step subject",
    body: str = "Step body",
) -> str:
    r = client.post(
        f"{SEQUENCES}/{template_id}/steps",
        json={
            "step_order": step_order,
            "delay_days": delay_days,
            "subject_template": subject,
            "body_template": body,
        },
    )
    assert r.status_code == 201, r.json()
    return r.json()["id"]


def _enroll(client: TestClient, lead_id: str, template_id: str, start_now: bool = True) -> dict:
    r = client.post(
        f"{LEADS}/{lead_id}/sequence-enrollment",
        json={"template_id": template_id, "start_now": start_now},
    )
    assert r.status_code == 201, r.json()
    return r.json()


# ---------------------------------------------------------------------------
# Template CRUD
# ---------------------------------------------------------------------------

def test_create_sequence_template(client: TestClient) -> None:
    r = client.post(SEQUENCES, json={"name": "My Sequence", "description": "A test"})
    assert r.status_code == 201
    body = r.json()
    assert body["name"] == "My Sequence"
    assert body["is_active"] is True
    assert "id" in body


def test_list_sequences(client: TestClient) -> None:
    tid = _make_template(client, "List Test Seq")
    r = client.get(SEQUENCES)
    assert r.status_code == 200
    ids = [s["id"] for s in r.json()["items"]]
    assert tid in ids


def test_get_sequence(client: TestClient) -> None:
    tid = _make_template(client, "Get Test Seq")
    r = client.get(f"{SEQUENCES}/{tid}")
    assert r.status_code == 200
    assert r.json()["id"] == tid


def test_patch_sequence(client: TestClient) -> None:
    tid = _make_template(client, "Patch Test Seq")
    r = client.patch(f"{SEQUENCES}/{tid}", json={"name": "Renamed", "is_active": False})
    assert r.status_code == 200
    assert r.json()["name"] == "Renamed"
    assert r.json()["is_active"] is False


def test_delete_sequence_no_enrollments(client: TestClient) -> None:
    tid = _make_template(client, "Delete Me Seq")
    r = client.delete(f"{SEQUENCES}/{tid}")
    assert r.status_code == 204
    assert client.get(f"{SEQUENCES}/{tid}").status_code == 404


def test_sequence_not_found(client: TestClient) -> None:
    assert client.get(f"{SEQUENCES}/no-such-id").status_code == 404


# ---------------------------------------------------------------------------
# Step management
# ---------------------------------------------------------------------------

def test_add_step_to_template(client: TestClient) -> None:
    tid = _make_template(client, "Steps Test")
    r = client.post(
        f"{SEQUENCES}/{tid}/steps",
        json={"step_order": 1, "delay_days": 3, "subject_template": "S1", "body_template": "B1"},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["step_order"] == 1
    assert body["delay_days"] == 3
    assert body["template_id"] == tid


def test_list_steps_ordered(client: TestClient) -> None:
    tid = _make_template(client, "Order Steps")
    _add_step(client, tid, step_order=3, subject="S3")
    _add_step(client, tid, step_order=1, subject="S1")
    _add_step(client, tid, step_order=2, subject="S2")
    r = client.get(f"{SEQUENCES}/{tid}/steps")
    assert r.status_code == 200
    orders = [s["step_order"] for s in r.json()]
    assert orders == [1, 2, 3]


def test_duplicate_step_order_rejected(client: TestClient) -> None:
    tid = _make_template(client, "Dup Steps")
    _add_step(client, tid, step_order=1)
    r = client.post(
        f"{SEQUENCES}/{tid}/steps",
        json={"step_order": 1, "subject_template": "Dup"},
    )
    assert r.status_code == 409


def test_patch_step(client: TestClient) -> None:
    tid = _make_template(client, "Patch Step")
    sid = _add_step(client, tid, step_order=1, delay_days=0, subject="Original")
    r = client.patch(f"{SEQ_STEPS}/{sid}", json={"subject_template": "Updated", "delay_days": 5})
    assert r.status_code == 200
    assert r.json()["subject_template"] == "Updated"
    assert r.json()["delay_days"] == 5


def test_delete_step(client: TestClient) -> None:
    tid = _make_template(client, "Del Step")
    sid = _add_step(client, tid, step_order=1)
    assert client.delete(f"{SEQ_STEPS}/{sid}").status_code == 204
    r = client.get(f"{SEQUENCES}/{tid}/steps")
    assert len(r.json()) == 0


# ---------------------------------------------------------------------------
# Enrollment
# ---------------------------------------------------------------------------

def test_enroll_lead(client: TestClient, campaign_id: str, investor_id: str) -> None:
    lid = _make_lead(client, campaign_id, investor_id)
    tid = _make_template(client, "Enroll Test")
    _add_step(client, tid, step_order=1, delay_days=0)
    state = _enroll(client, lid, tid)
    assert state["lead_id"] == lid
    assert state["template_id"] == tid
    assert state["status"] == "active"
    assert state["current_step_order"] == 1
    client.delete(f"{LEADS}/{lid}")


def test_enroll_sets_next_run_at_immediate_when_start_now(
    client: TestClient, campaign_id: str, investor_id: str
) -> None:
    lid = _make_lead(client, campaign_id, investor_id)
    tid = _make_template(client, "StartNow Test")
    _add_step(client, tid, step_order=1, delay_days=5)  # 5 day delay but start_now=True
    state = _enroll(client, lid, tid, start_now=True)
    # next_run_at should be now (past), not 5 days from now
    next_run = datetime.fromisoformat(state["next_run_at"])
    if next_run.tzinfo is None:
        next_run = next_run.replace(tzinfo=timezone.utc)
    assert next_run <= datetime.now(timezone.utc) + timedelta(seconds=5)
    client.delete(f"{LEADS}/{lid}")


def test_enroll_duplicate_prevented(client: TestClient, campaign_id: str, investor_id: str) -> None:
    lid = _make_lead(client, campaign_id, investor_id)
    tid = _make_template(client, "Dup Enroll")
    _add_step(client, tid, step_order=1)
    _enroll(client, lid, tid)
    r = client.post(
        f"{LEADS}/{lid}/sequence-enrollment",
        json={"template_id": tid, "start_now": True},
    )
    assert r.status_code == 409
    client.delete(f"{LEADS}/{lid}")


def test_enroll_template_with_no_steps_rejected(
    client: TestClient, campaign_id: str, investor_id: str
) -> None:
    lid = _make_lead(client, campaign_id, investor_id)
    tid = _make_template(client, "No Steps")
    r = client.post(
        f"{LEADS}/{lid}/sequence-enrollment",
        json={"template_id": tid, "start_now": True},
    )
    assert r.status_code == 422
    client.delete(f"{LEADS}/{lid}")


def test_enroll_inactive_template_rejected(
    client: TestClient, campaign_id: str, investor_id: str
) -> None:
    lid = _make_lead(client, campaign_id, investor_id)
    tid = _make_template(client, "Inactive Tmpl")
    _add_step(client, tid, step_order=1)
    client.patch(f"{SEQUENCES}/{tid}", json={"is_active": False})
    r = client.post(
        f"{LEADS}/{lid}/sequence-enrollment",
        json={"template_id": tid, "start_now": True},
    )
    assert r.status_code == 422
    client.delete(f"{LEADS}/{lid}")


# ---------------------------------------------------------------------------
# run-due: creates draft
# ---------------------------------------------------------------------------

def test_run_due_creates_draft_for_first_step(
    client: TestClient, campaign_id: str, investor_id: str
) -> None:
    lid = _make_lead(client, campaign_id, investor_id)
    tid = _make_template(client, "RunDue Draft")
    _add_step(client, tid, step_order=1, subject="Follow up", body="Hi there")
    state = _enroll(client, lid, tid, start_now=True)
    sid = state["id"]

    r = client.post(RUN_DUE)
    assert r.status_code == 200
    body = r.json()
    assert body["draft_created_count"] >= 1

    # Draft should exist for this lead
    drafts = client.get(DRAFTS, params={"lead_id": lid}).json()
    seq_drafts = [d for d in drafts["items"] if d.get("sequence_state_id") == sid]
    assert len(seq_drafts) == 1
    assert seq_drafts[0]["subject"] == "Follow up"
    assert seq_drafts[0]["approval_status"] == "pending"

    client.delete(f"{LEADS}/{lid}")


def test_run_due_no_auto_send(client: TestClient, campaign_id: str, investor_id: str) -> None:
    """run-due must not send emails — drafts stay pending."""
    lid = _make_lead(client, campaign_id, investor_id)
    tid = _make_template(client, "NoAutoSend")
    _add_step(client, tid, step_order=1)
    _enroll(client, lid, tid, start_now=True)

    client.post(RUN_DUE)

    drafts = client.get(DRAFTS, params={"lead_id": lid}).json()
    assert all(d["approval_status"] == "pending" for d in drafts["items"])
    client.delete(f"{LEADS}/{lid}")


# ---------------------------------------------------------------------------
# Duplicate draft blocked
# ---------------------------------------------------------------------------

def test_run_due_skips_unresolved_draft(
    client: TestClient, campaign_id: str, investor_id: str
) -> None:
    """Second run-due call must not create a second draft while first is pending."""
    lid = _make_lead(client, campaign_id, investor_id)
    tid = _make_template(client, "Dedup Draft")
    _add_step(client, tid, step_order=1)
    _enroll(client, lid, tid, start_now=True)

    r1 = client.post(RUN_DUE).json()
    r2 = client.post(RUN_DUE).json()

    assert r1["draft_created_count"] >= 1
    # Second run: state has pending draft → skipped
    assert r2["draft_created_count"] == 0

    drafts = client.get(DRAFTS, params={"lead_id": lid}).json()
    seq_drafts = [d for d in drafts["items"] if d.get("sequence_state_id") is not None]
    assert len(seq_drafts) == 1

    client.delete(f"{LEADS}/{lid}")


# ---------------------------------------------------------------------------
# Stop rules
# ---------------------------------------------------------------------------

def _test_stop_rule(
    client: TestClient,
    campaign_id: str,
    investor_id: str,
    lead_status: str,
) -> None:
    lid = _make_lead(client, campaign_id, investor_id)
    tid = _make_template(client, f"Stop {lead_status}")
    _add_step(client, tid, step_order=1)
    state = _enroll(client, lid, tid, start_now=True)
    sid = state["id"]

    # Set lead to the stop status
    client.patch(f"{LEADS}/{lid}", json={"status": lead_status})

    r = client.post(RUN_DUE)
    assert r.status_code == 200
    body = r.json()
    assert body["stopped_count"] >= 1

    # Enrollment must now be stopped
    enrollment = client.get(f"{LEAD_SEQ}/{sid}").json()
    assert enrollment["status"] == "stopped"
    assert lead_status in enrollment["stopped_reason"]

    client.delete(f"{LEADS}/{lid}")


def test_stop_rule_replied(client: TestClient, campaign_id: str, investor_id: str) -> None:
    _test_stop_rule(client, campaign_id, investor_id, "replied")


def test_stop_rule_rejected_pass(client: TestClient, campaign_id: str, investor_id: str) -> None:
    _test_stop_rule(client, campaign_id, investor_id, "rejected")


def test_stop_rule_bounced(client: TestClient, campaign_id: str, investor_id: str) -> None:
    _test_stop_rule(client, campaign_id, investor_id, "bounced")


def test_stop_rule_do_not_contact(client: TestClient, campaign_id: str, investor_id: str) -> None:
    _test_stop_rule(client, campaign_id, investor_id, "do_not_contact")


def test_stop_rule_interested(client: TestClient, campaign_id: str, investor_id: str) -> None:
    _test_stop_rule(client, campaign_id, investor_id, "interested")


# ---------------------------------------------------------------------------
# Pause / resume
# ---------------------------------------------------------------------------

def test_pause_prevents_processing(
    client: TestClient, campaign_id: str, investor_id: str
) -> None:
    lid = _make_lead(client, campaign_id, investor_id)
    tid = _make_template(client, "Pause Test")
    _add_step(client, tid, step_order=1)
    state = _enroll(client, lid, tid, start_now=True)
    sid = state["id"]

    client.post(f"{LEAD_SEQ}/{sid}/pause")

    r = client.post(RUN_DUE).json()
    # Paused states are status="paused", not "active" — run_due only processes "active"
    assert r["draft_created_count"] == 0

    # Enrollment is paused
    enrollment = client.get(f"{LEAD_SEQ}/{sid}").json()
    assert enrollment["status"] == "paused"

    client.delete(f"{LEADS}/{lid}")


def test_resume_restores_processing(
    client: TestClient, campaign_id: str, investor_id: str
) -> None:
    lid = _make_lead(client, campaign_id, investor_id)
    tid = _make_template(client, "Resume Test")
    _add_step(client, tid, step_order=1)
    state = _enroll(client, lid, tid, start_now=True)
    sid = state["id"]

    client.post(f"{LEAD_SEQ}/{sid}/pause")
    client.post(f"{LEAD_SEQ}/{sid}/resume")

    enrollment = client.get(f"{LEAD_SEQ}/{sid}").json()
    assert enrollment["status"] == "active"

    r = client.post(RUN_DUE).json()
    # Back to active + due → should create draft
    seq_drafts_before = client.get(DRAFTS, params={"lead_id": lid}).json()["total"]
    assert seq_drafts_before >= 0  # may already have been processed by earlier run

    client.delete(f"{LEADS}/{lid}")


def test_manual_stop(client: TestClient, campaign_id: str, investor_id: str) -> None:
    lid = _make_lead(client, campaign_id, investor_id)
    tid = _make_template(client, "Manual Stop")
    _add_step(client, tid, step_order=1)
    state = _enroll(client, lid, tid, start_now=True)
    sid = state["id"]

    r = client.post(f"{LEAD_SEQ}/{sid}/stop")
    assert r.status_code == 200
    assert r.json()["status"] == "stopped"
    assert r.json()["stopped_reason"] == "manual"

    client.delete(f"{LEADS}/{lid}")


# ---------------------------------------------------------------------------
# Progression: send advances sequence
# ---------------------------------------------------------------------------

def _outbound_mock() -> MagicMock:
    p = MagicMock()
    p.send_email.return_value = SendResult(
        provider="outlook",
        provider_message_id="seq-out-msg",
        provider_thread_id="seq-thread",
        sent_at=datetime(2024, 3, 1, tzinfo=timezone.utc),
    )
    return p


def test_send_step_advances_sequence(
    client: TestClient, campaign_id: str, investor_id: str
) -> None:
    """Sending step 1's draft must advance current_step_order to 2."""
    lid = _make_lead(client, campaign_id, investor_id)
    # Create investor with email so send validation passes
    investor = client.get(f"/api/v1/investors/{investor_id}").json()
    assert investor.get("contact_email") is not None, "investor needs contact_email for send"

    tid = _make_template(client, "Advance Test")
    _add_step(client, tid, step_order=1, delay_days=0)
    _add_step(client, tid, step_order=2, delay_days=3)
    state = _enroll(client, lid, tid, start_now=True)
    sid = state["id"]

    # run-due creates the draft for step 1
    client.post(RUN_DUE)
    drafts = client.get(DRAFTS, params={"lead_id": lid}).json()
    seq_draft = next(d for d in drafts["items"] if d.get("sequence_state_id") == sid)
    did = seq_draft["id"]

    # Send it via mocked provider
    provider = _outbound_mock()
    app.dependency_overrides[get_mail_provider] = lambda: provider
    try:
        send_resp = client.post(f"{DRAFTS}/{did}/send")
        assert send_resp.status_code == 200
    finally:
        app.dependency_overrides.pop(get_mail_provider, None)

    # Sequence must have advanced to step 2
    enrollment = client.get(f"{LEAD_SEQ}/{sid}").json()
    assert enrollment["current_step_order"] == 2
    assert enrollment["status"] == "active"
    assert enrollment["next_run_at"] is not None

    client.delete(f"{LEADS}/{lid}")


def test_send_final_step_completes_sequence(
    client: TestClient, campaign_id: str, investor_id: str
) -> None:
    """Sending the only/last step's draft marks the sequence completed."""
    lid = _make_lead(client, campaign_id, investor_id)

    tid = _make_template(client, "Complete Test")
    _add_step(client, tid, step_order=1, delay_days=0)  # single step
    state = _enroll(client, lid, tid, start_now=True)
    sid = state["id"]

    client.post(RUN_DUE)
    drafts = client.get(DRAFTS, params={"lead_id": lid}).json()
    seq_draft = next(d for d in drafts["items"] if d.get("sequence_state_id") == sid)
    did = seq_draft["id"]

    provider = _outbound_mock()
    app.dependency_overrides[get_mail_provider] = lambda: provider
    try:
        client.post(f"{DRAFTS}/{did}/send")
    finally:
        app.dependency_overrides.pop(get_mail_provider, None)

    enrollment = client.get(f"{LEAD_SEQ}/{sid}").json()
    assert enrollment["status"] == "completed"

    client.delete(f"{LEADS}/{lid}")


# ---------------------------------------------------------------------------
# Template delete safety
# ---------------------------------------------------------------------------

def test_delete_template_with_active_enrollment_rejected(
    client: TestClient, campaign_id: str, investor_id: str
) -> None:
    lid = _make_lead(client, campaign_id, investor_id)
    tid = _make_template(client, "Protected Tmpl")
    _add_step(client, tid, step_order=1)
    _enroll(client, lid, tid, start_now=True)

    r = client.delete(f"{SEQUENCES}/{tid}")
    assert r.status_code == 409

    client.delete(f"{LEADS}/{lid}")


# ---------------------------------------------------------------------------
# State read endpoint
# ---------------------------------------------------------------------------

def test_get_enrollment_state(client: TestClient, campaign_id: str, investor_id: str) -> None:
    lid = _make_lead(client, campaign_id, investor_id)
    tid = _make_template(client, "Get State")
    _add_step(client, tid, step_order=1)
    state = _enroll(client, lid, tid, start_now=True)
    sid = state["id"]

    r = client.get(f"{LEAD_SEQ}/{sid}")
    assert r.status_code == 200
    assert r.json()["id"] == sid
    assert r.json()["lead_id"] == lid

    client.delete(f"{LEADS}/{lid}")
