"""
Tests for:
  POST /api/v1/mail/sync-replies  — reply sync
  GET  /api/v1/replies            — inbound message list
  GET  /api/v1/replies/{id}       — inbound message detail with next_action

All provider inbox responses are mocked — no real Microsoft Graph calls.
"""
from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.api.v1.deps import get_mail_provider
from app.main import app
from app.services.mail_providers.base import InboundMessage

CAMPAIGNS = "/api/v1/campaigns"
INVESTORS = "/api/v1/investors"
LEADS = "/api/v1/leads"
DRAFTS = "/api/v1/drafts"
SYNC = "/api/v1/mail/sync-replies"
REPLIES = "/api/v1/replies"

_RECEIVED_AT = datetime(2024, 2, 10, 9, 0, 0, tzinfo=timezone.utc)


_REPLY_INVESTOR_EMAIL = "reply-investor@replies-test.com"


def _inbound(
    provider_message_id: str = "inbound-msg-1",
    thread_id: str | None = "thread-abc",
    from_email: str = _REPLY_INVESTOR_EMAIL,
    subject: str = "Re: Introduction",
    body_preview: str = "Sounds interesting, let's chat!",
) -> InboundMessage:
    return InboundMessage(
        provider_message_id=provider_message_id,
        provider_thread_id=thread_id,
        subject=subject,
        body_preview=body_preview,
        from_email=from_email,
        from_name="Test Investor",
        received_at=_RECEIVED_AT,
    )


def _mock_provider(messages: list[InboundMessage]) -> MagicMock:
    p = MagicMock()
    p.fetch_inbox_messages.return_value = messages
    return p


# ---------------------------------------------------------------------------
# Module-scoped fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def campaign_id(client: TestClient) -> str:  # type: ignore[return]
    r = client.post(CAMPAIGNS, json={"name": "Reply Test Campaign", "status": "active"})
    assert r.status_code == 201
    cid = r.json()["id"]
    yield cid
    client.delete(f"{CAMPAIGNS}/{cid}")


@pytest.fixture(scope="module")
def investor_id(client: TestClient) -> str:  # type: ignore[return]
    r = client.post(
        INVESTORS,
        json={"investor_name": "Reply Test Investor", "contact_email": _REPLY_INVESTOR_EMAIL},
    )
    assert r.status_code == 201
    iid = r.json()["id"]
    yield iid
    client.delete(f"{INVESTORS}/{iid}")


@pytest.fixture(scope="module")
def sent_lead_id(client: TestClient, campaign_id: str, investor_id: str) -> str:  # type: ignore[return]
    """Lead that is in 'sent' state, simulating a delivered outreach email."""
    r = client.post(LEADS, json={"campaign_id": campaign_id, "investor_id": investor_id})
    assert r.status_code == 201
    lid = r.json()["id"]
    client.patch(f"{LEADS}/{lid}", json={"status": "sent"})
    yield lid
    client.delete(f"{LEADS}/{lid}")


# ---------------------------------------------------------------------------
# Sync: matched reply (thread_id match)
# ---------------------------------------------------------------------------


def test_sync_matched_by_thread_id(
    client: TestClient, campaign_id: str, investor_id: str
) -> None:
    """Full end-to-end: outbound sent → inbound reply matched by thread_id."""
    # Create lead + draft, simulate send via mocked outbound provider
    from app.services.mail_providers.base import SendResult

    outbound_provider = MagicMock()
    outbound_provider.send_email.return_value = SendResult(
        provider="outlook",
        provider_message_id="out-msg-1",
        provider_thread_id="thread-xyz",
        sent_at=datetime(2024, 2, 9, 8, 0, 0, tzinfo=timezone.utc),
    )
    app.dependency_overrides[get_mail_provider] = lambda: outbound_provider

    r_lead = client.post(LEADS, json={"campaign_id": campaign_id, "investor_id": investor_id})
    lid = r_lead.json()["id"]
    r_draft = client.post(DRAFTS, json={"lead_id": lid, "subject": "Hello", "body": "Hi there"})
    did = r_draft.json()["id"]
    client.post(f"{DRAFTS}/{did}/send")

    # Now mock inbound reply with same thread_id
    inbound_provider = _mock_provider([
        _inbound(
            provider_message_id="reply-msg-1",
            thread_id="thread-xyz",
            body_preview="Sounds interesting, let's chat!",
        )
    ])
    app.dependency_overrides[get_mail_provider] = lambda: inbound_provider

    try:
        resp = client.post(SYNC)
        assert resp.status_code == 200
        body = resp.json()
        assert body["fetched_count"] == 1
        assert body["matched_count"] == 1
        assert body["unmatched_count"] == 0
        assert body["created_count"] == 1

        # Lead should be "replied"
        lead = client.get(f"{LEADS}/{lid}").json()
        assert lead["status"] == "replied"
    finally:
        app.dependency_overrides.pop(get_mail_provider, None)
        # cleanup
        client.delete(f"{LEADS}/{lid}")


def test_sync_matched_by_sender_email(client: TestClient, sent_lead_id: str) -> None:
    """Reply matched via investor contact_email when no thread_id is available."""
    provider = _mock_provider([
        _inbound(
            provider_message_id="reply-by-email-1",
            thread_id=None,  # no thread_id — fall back to email matching
            from_email=_REPLY_INVESTOR_EMAIL,
            body_preview="I'm interested, please send more details.",
        )
    ])
    app.dependency_overrides[get_mail_provider] = lambda: provider
    try:
        resp = client.post(SYNC)
        assert resp.status_code == 200
        body = resp.json()
        assert body["matched_count"] >= 1
        assert body["created_count"] >= 1

        lead = client.get(f"{LEADS}/{sent_lead_id}").json()
        assert lead["status"] == "replied"
    finally:
        app.dependency_overrides.pop(get_mail_provider, None)


# ---------------------------------------------------------------------------
# Sync: unmatched reply
# ---------------------------------------------------------------------------


def test_sync_unmatched_reply(client: TestClient) -> None:
    """Inbound from unknown sender is stored with lead_id=None."""
    provider = _mock_provider([
        _inbound(
            provider_message_id="unmatched-msg-99",
            thread_id="thread-unknown",
            from_email="stranger@nowhere.com",
            body_preview="Who are you?",
        )
    ])
    app.dependency_overrides[get_mail_provider] = lambda: provider
    try:
        resp = client.post(SYNC)
        assert resp.status_code == 200
        body = resp.json()
        assert body["unmatched_count"] >= 1
        assert body["created_count"] >= 1

        # The reply should appear in /replies with lead_id=null
        replies = client.get(REPLIES, params={"matched": "false"}).json()
        ids = [r["id"] for r in replies["items"]]
        # find the one we just created
        unmatched = [r for r in replies["items"] if r["from_email"] == "stranger@nowhere.com"]
        assert len(unmatched) >= 1
        assert unmatched[0]["lead_id"] is None
    finally:
        app.dependency_overrides.pop(get_mail_provider, None)


# ---------------------------------------------------------------------------
# Sync: deduplication
# ---------------------------------------------------------------------------


def test_sync_duplicate_is_ignored(client: TestClient, sent_lead_id: str) -> None:
    """Syncing the same provider_message_id twice must not create duplicate rows."""
    provider = _mock_provider([
        _inbound(provider_message_id="dedup-test-msg", thread_id=None, from_email="stranger2@test.com")
    ])
    app.dependency_overrides[get_mail_provider] = lambda: provider
    try:
        r1 = client.post(SYNC).json()
        r2 = client.post(SYNC).json()
        assert r1["created_count"] >= 1
        # Second sync: same message → skipped, created_count should not increase
        assert r2["created_count"] == 0
    finally:
        app.dependency_overrides.pop(get_mail_provider, None)


# ---------------------------------------------------------------------------
# Sync: provider error
# ---------------------------------------------------------------------------


def test_sync_provider_error(client: TestClient) -> None:
    from app.services.mail_providers.base import ProviderError

    provider = MagicMock()
    provider.fetch_inbox_messages.side_effect = ProviderError("Graph unavailable")
    app.dependency_overrides[get_mail_provider] = lambda: provider
    try:
        resp = client.post(SYNC)
        assert resp.status_code == 502
    finally:
        app.dependency_overrides.pop(get_mail_provider, None)


# ---------------------------------------------------------------------------
# Inbound message creates Message row
# ---------------------------------------------------------------------------


def test_sync_creates_inbound_message_row(client: TestClient, sent_lead_id: str) -> None:
    provider = _mock_provider([
        _inbound(
            provider_message_id="row-check-msg",
            thread_id=None,
            from_email=_REPLY_INVESTOR_EMAIL,
            subject="Re: Hello",
            body_preview="Sounds good, let's schedule a meeting.",
        )
    ])
    app.dependency_overrides[get_mail_provider] = lambda: provider
    try:
        client.post(SYNC)
        replies = client.get(REPLIES).json()
        found = [r for r in replies["items"] if r["provider_message_id"] == "row-check-msg"]
        assert len(found) == 1
        msg = found[0]
        assert msg["from_email"] == _REPLY_INVESTOR_EMAIL
        assert msg["subject"] == "Re: Hello"
    finally:
        app.dependency_overrides.pop(get_mail_provider, None)


# ---------------------------------------------------------------------------
# Classification
# ---------------------------------------------------------------------------


def test_classifier_interested() -> None:
    from app.services.reply_classifier import ReplyClassifier
    c = ReplyClassifier()
    assert c.classify("Re: Intro", "This sounds interesting, let's chat!") == "interested"


def test_classifier_pass() -> None:
    from app.services.reply_classifier import ReplyClassifier
    c = ReplyClassifier()
    assert c.classify("Re: Your email", "This is not a fit for us, we pass on this.") == "pass"


def test_classifier_ask_for_deck() -> None:
    from app.services.reply_classifier import ReplyClassifier
    c = ReplyClassifier()
    assert c.classify("Re: Intro", "Can you send the pitch deck?") == "ask_for_deck"


def test_classifier_bounced() -> None:
    from app.services.reply_classifier import ReplyClassifier
    c = ReplyClassifier()
    assert c.classify("Delivery failed", "undeliverable address") == "bounced"


def test_classifier_maybe_later() -> None:
    from app.services.reply_classifier import ReplyClassifier
    c = ReplyClassifier()
    assert c.classify("Re: Intro", "Not right now, check back in a few months.") == "maybe_later"


def test_classifier_redirect() -> None:
    from app.services.reply_classifier import ReplyClassifier
    c = ReplyClassifier()
    assert c.classify("Re:", "Please contact my colleague Sarah.") == "redirect"


def test_classifier_unclear() -> None:
    from app.services.reply_classifier import ReplyClassifier
    c = ReplyClassifier()
    assert c.classify("Hi", "Thanks for reaching out.") == "unclear"


# ---------------------------------------------------------------------------
# Next-action suggestion
# ---------------------------------------------------------------------------


def test_next_action_interested() -> None:
    from app.services.reply_classifier import ReplyClassifier
    c = ReplyClassifier()
    na = c.next_action("interested")
    assert na.action_type == "schedule_meeting"
    assert na.suggested_status == "replied"


def test_next_action_pass() -> None:
    from app.services.reply_classifier import ReplyClassifier
    c = ReplyClassifier()
    na = c.next_action("pass")
    assert na.action_type == "close_lead"
    assert na.suggested_status == "rejected"


def test_next_action_bounced() -> None:
    from app.services.reply_classifier import ReplyClassifier
    c = ReplyClassifier()
    na = c.next_action("bounced")
    assert na.action_type == "mark_bounced"
    assert na.suggested_status == "bounced"


# ---------------------------------------------------------------------------
# /replies list endpoint
# ---------------------------------------------------------------------------


def test_list_replies_returns_only_inbound(client: TestClient, sent_lead_id: str) -> None:
    provider = _mock_provider([
        _inbound(
            provider_message_id="list-test-inbound",
            thread_id=None,
            from_email=_REPLY_INVESTOR_EMAIL,
            body_preview="I'm interested!",
        )
    ])
    app.dependency_overrides[get_mail_provider] = lambda: provider
    try:
        client.post(SYNC)
        resp = client.get(REPLIES)
        assert resp.status_code == 200
        body = resp.json()
        assert body["total"] >= 1
        from_emails = [r.get("from_email") for r in body["items"]]
        assert _REPLY_INVESTOR_EMAIL in from_emails
    finally:
        app.dependency_overrides.pop(get_mail_provider, None)


def test_list_replies_filter_by_lead_id(client: TestClient, sent_lead_id: str) -> None:
    resp = client.get(REPLIES, params={"lead_id": sent_lead_id})
    assert resp.status_code == 200
    body = resp.json()
    assert all(r["lead_id"] == sent_lead_id for r in body["items"])


def test_list_replies_filter_by_classification(client: TestClient) -> None:
    resp = client.get(REPLIES, params={"classification": "interested"})
    assert resp.status_code == 200
    body = resp.json()
    assert all(r["classification"] == "interested" for r in body["items"])


def test_list_replies_filter_matched_true(client: TestClient) -> None:
    resp = client.get(REPLIES, params={"matched": "true"})
    assert resp.status_code == 200
    body = resp.json()
    assert all(r["lead_id"] is not None for r in body["items"])


def test_list_replies_filter_matched_false(client: TestClient) -> None:
    resp = client.get(REPLIES, params={"matched": "false"})
    assert resp.status_code == 200
    body = resp.json()
    assert all(r["lead_id"] is None for r in body["items"])


# ---------------------------------------------------------------------------
# /replies/{id} detail endpoint
# ---------------------------------------------------------------------------


def test_get_reply_detail(client: TestClient, sent_lead_id: str) -> None:
    """GET /replies/{id} returns classification and next_action."""
    provider = _mock_provider([
        _inbound(
            provider_message_id="detail-test-msg",
            thread_id=None,
            from_email=_REPLY_INVESTOR_EMAIL,
            body_preview="This is interesting, let's chat!",
        )
    ])
    app.dependency_overrides[get_mail_provider] = lambda: provider
    try:
        client.post(SYNC)
        replies = client.get(REPLIES).json()
        target = next(r for r in replies["items"] if r["provider_message_id"] == "detail-test-msg")
        mid = target["id"]

        resp = client.get(f"{REPLIES}/{mid}")
        assert resp.status_code == 200
        detail = resp.json()
        assert detail["classification"] == "interested"
        assert detail["next_action"] is not None
        assert detail["next_action"]["action_type"] == "schedule_meeting"
        assert detail["next_action"]["suggested_status"] == "replied"
        assert "reason" in detail["next_action"]
    finally:
        app.dependency_overrides.pop(get_mail_provider, None)


def test_get_reply_detail_with_lead_ref(client: TestClient, sent_lead_id: str) -> None:
    """Detail endpoint includes matched lead reference."""
    replies_resp = client.get(REPLIES, params={"lead_id": sent_lead_id}).json()
    if not replies_resp["items"]:
        pytest.skip("No matched replies for this lead yet")
    mid = replies_resp["items"][0]["id"]
    detail = client.get(f"{REPLIES}/{mid}").json()
    assert detail["lead"] is not None
    assert detail["lead"]["id"] == sent_lead_id


def test_get_reply_not_found(client: TestClient) -> None:
    assert client.get(f"{REPLIES}/no-such-id").status_code == 404


def test_get_outbound_via_replies_returns_404(
    client: TestClient, campaign_id: str, investor_id: str
) -> None:
    """Outbound messages must not be accessible via /replies/{id}."""
    from app.services.mail_providers.base import SendResult

    outbound_provider = MagicMock()
    outbound_provider.send_email.return_value = SendResult(
        provider="outlook",
        provider_message_id="out-exclusive-2",
        provider_thread_id="t-exclusive-2",
        sent_at=datetime(2024, 2, 9, 8, 0, 0, tzinfo=timezone.utc),
    )
    app.dependency_overrides[get_mail_provider] = lambda: outbound_provider

    try:
        r_lead = client.post(LEADS, json={"campaign_id": campaign_id, "investor_id": investor_id})
        lid = r_lead.json()["id"]
        r_draft = client.post(DRAFTS, json={"lead_id": lid, "subject": "X", "body": "Y"})
        did = r_draft.json()["id"]
        send_resp = client.post(f"{DRAFTS}/{did}/send").json()
        out_msg_id = send_resp["message_id"]

        resp = client.get(f"{REPLIES}/{out_msg_id}")
        assert resp.status_code == 404
    finally:
        app.dependency_overrides.pop(get_mail_provider, None)
        client.delete(f"{LEADS}/{lid}")
