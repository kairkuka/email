"""
API tests for /api/v1/drafts and /api/v1/messages.

The mail provider is overridden via dependency_overrides so no real network
calls are made.  Each test that triggers a send injects a fresh mock so
assertions are isolated.
"""
from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.api.v1.deps import get_mail_provider
from app.main import app
from app.services.mail_providers.base import SendResult

CAMPAIGNS = "/api/v1/campaigns"
INVESTORS = "/api/v1/investors"
LEADS = "/api/v1/leads"
DRAFTS = "/api/v1/drafts"
MESSAGES = "/api/v1/messages"

_SENT_AT = datetime(2024, 1, 15, 12, 0, 0, tzinfo=timezone.utc)


def _mock_provider(
    message_id: str = "graph-msg-id",
    thread_id: str = "graph-thread-id",
) -> MagicMock:
    provider = MagicMock()
    provider.send_email.return_value = SendResult(
        provider="outlook",
        provider_message_id=message_id,
        provider_thread_id=thread_id,
        sent_at=_SENT_AT,
    )
    return provider


# ---------------------------------------------------------------------------
# Module-scoped fixtures: campaign, investor, lead
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def campaign_id(client: TestClient) -> str:  # type: ignore[return]
    r = client.post(CAMPAIGNS, json={"name": "Draft Test Campaign", "status": "active"})
    assert r.status_code == 201
    cid = r.json()["id"]
    yield cid
    client.delete(f"{CAMPAIGNS}/{cid}")


@pytest.fixture(scope="module")
def investor_id(client: TestClient) -> str:  # type: ignore[return]
    r = client.post(
        INVESTORS,
        json={"investor_name": "Draft Test Investor", "contact_email": "investor@example.com"},
    )
    assert r.status_code == 201
    iid = r.json()["id"]
    yield iid
    client.delete(f"{INVESTORS}/{iid}")


@pytest.fixture(scope="module")
def lead_id(client: TestClient, campaign_id: str, investor_id: str) -> str:  # type: ignore[return]
    r = client.post(LEADS, json={"campaign_id": campaign_id, "investor_id": investor_id})
    assert r.status_code == 201
    lid = r.json()["id"]
    yield lid
    client.delete(f"{LEADS}/{lid}")


# ---------------------------------------------------------------------------
# Draft CRUD
# ---------------------------------------------------------------------------


def test_create_draft(client: TestClient, lead_id: str) -> None:
    resp = client.post(
        DRAFTS,
        json={"lead_id": lead_id, "subject": "Hello", "body": "World"},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["lead_id"] == lead_id
    assert body["subject"] == "Hello"
    assert body["body"] == "World"
    assert body["approval_status"] == "pending"
    assert "id" in body
    client.delete(f"{DRAFTS}/{body['id']}") if False else None  # cleanup handled below


@pytest.fixture
def draft(client: TestClient, lead_id: str):
    r = client.post(DRAFTS, json={"lead_id": lead_id, "subject": "Sub", "body": "Bod"})
    assert r.status_code == 201
    data = r.json()
    yield data


def test_create_draft_invalid_lead(client: TestClient) -> None:
    resp = client.post(DRAFTS, json={"lead_id": "nonexistent"})
    assert resp.status_code == 422


def test_get_draft(client: TestClient, draft: dict) -> None:
    resp = client.get(f"{DRAFTS}/{draft['id']}")
    assert resp.status_code == 200
    assert resp.json()["id"] == draft["id"]


def test_get_draft_not_found(client: TestClient) -> None:
    assert client.get(f"{DRAFTS}/no-such-id").status_code == 404


def test_list_drafts(client: TestClient, draft: dict, lead_id: str) -> None:
    resp = client.get(DRAFTS)
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] >= 1
    ids = [d["id"] for d in body["items"]]
    assert draft["id"] in ids


def test_list_drafts_filter_by_lead(client: TestClient, draft: dict, lead_id: str) -> None:
    resp = client.get(DRAFTS, params={"lead_id": lead_id})
    assert resp.status_code == 200
    body = resp.json()
    assert all(d["lead_id"] == lead_id for d in body["items"])


def test_list_drafts_filter_by_status(client: TestClient, draft: dict) -> None:
    resp = client.get(DRAFTS, params={"approval_status": "pending"})
    assert resp.status_code == 200
    body = resp.json()
    assert all(d["approval_status"] == "pending" for d in body["items"])


def test_patch_draft(client: TestClient, draft: dict) -> None:
    resp = client.patch(
        f"{DRAFTS}/{draft['id']}",
        json={"subject": "Updated Subject", "approval_status": "approved"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["subject"] == "Updated Subject"
    assert body["approval_status"] == "approved"


def test_patch_draft_not_found(client: TestClient) -> None:
    resp = client.patch(f"{DRAFTS}/ghost", json={"subject": "x"})
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Send
# ---------------------------------------------------------------------------


def test_send_draft_success(client: TestClient, lead_id: str) -> None:
    r = client.post(DRAFTS, json={"lead_id": lead_id, "subject": "Send me", "body": "Body"})
    assert r.status_code == 201
    draft_id = r.json()["id"]

    provider = _mock_provider()
    app.dependency_overrides[get_mail_provider] = lambda: provider

    try:
        resp = client.post(f"{DRAFTS}/{draft_id}/send")
        assert resp.status_code == 200
        body = resp.json()
        assert body["provider"] == "outlook"
        assert body["provider_message_id"] == "graph-msg-id"
        assert body["provider_thread_id"] == "graph-thread-id"
        assert "message_id" in body
        assert body["lead_id"] == lead_id
    finally:
        app.dependency_overrides.pop(get_mail_provider, None)


def test_send_draft_marks_draft_sent(client: TestClient, lead_id: str) -> None:
    r = client.post(DRAFTS, json={"lead_id": lead_id, "subject": "Status test", "body": "x"})
    draft_id = r.json()["id"]

    provider = _mock_provider()
    app.dependency_overrides[get_mail_provider] = lambda: provider

    try:
        client.post(f"{DRAFTS}/{draft_id}/send")
        draft_after = client.get(f"{DRAFTS}/{draft_id}").json()
        assert draft_after["approval_status"] == "sent"
    finally:
        app.dependency_overrides.pop(get_mail_provider, None)


def test_send_draft_creates_message(client: TestClient, lead_id: str) -> None:
    r = client.post(DRAFTS, json={"lead_id": lead_id, "subject": "Msg test", "body": "body"})
    draft_id = r.json()["id"]

    provider = _mock_provider(message_id="msg-123", thread_id="thread-456")
    app.dependency_overrides[get_mail_provider] = lambda: provider

    try:
        send_resp = client.post(f"{DRAFTS}/{draft_id}/send").json()
        msg_id = send_resp["message_id"]

        msg = client.get(f"{MESSAGES}/{msg_id}").json()
        assert msg["provider"] == "outlook"
        assert msg["provider_message_id"] == "msg-123"
        assert msg["provider_thread_id"] == "thread-456"
        assert msg["direction"] == "outbound"
        assert msg["subject"] == "Msg test"
        assert msg["lead_id"] == lead_id
    finally:
        app.dependency_overrides.pop(get_mail_provider, None)


def test_send_draft_updates_lead_status(client: TestClient, campaign_id: str, investor_id: str) -> None:
    r_lead = client.post(LEADS, json={"campaign_id": campaign_id, "investor_id": investor_id})
    lid = r_lead.json()["id"]

    r_draft = client.post(DRAFTS, json={"lead_id": lid, "subject": "Lead status", "body": "x"})
    draft_id = r_draft.json()["id"]

    provider = _mock_provider()
    app.dependency_overrides[get_mail_provider] = lambda: provider

    try:
        client.post(f"{DRAFTS}/{draft_id}/send")
        lead = client.get(f"{LEADS}/{lid}").json()
        assert lead["status"] == "sent"
    finally:
        app.dependency_overrides.pop(get_mail_provider, None)


def test_send_draft_not_found(client: TestClient) -> None:
    provider = _mock_provider()
    app.dependency_overrides[get_mail_provider] = lambda: provider
    try:
        resp = client.post(f"{DRAFTS}/no-such-id/send")
        assert resp.status_code == 404
    finally:
        app.dependency_overrides.pop(get_mail_provider, None)


def test_send_draft_missing_body(client: TestClient, lead_id: str) -> None:
    r = client.post(DRAFTS, json={"lead_id": lead_id, "subject": "No body"})
    draft_id = r.json()["id"]

    provider = _mock_provider()
    app.dependency_overrides[get_mail_provider] = lambda: provider
    try:
        resp = client.post(f"{DRAFTS}/{draft_id}/send")
        assert resp.status_code == 422
    finally:
        app.dependency_overrides.pop(get_mail_provider, None)


def test_send_draft_already_sent(client: TestClient, lead_id: str) -> None:
    r = client.post(DRAFTS, json={"lead_id": lead_id, "subject": "Double send", "body": "x"})
    draft_id = r.json()["id"]

    provider = _mock_provider()
    app.dependency_overrides[get_mail_provider] = lambda: provider
    try:
        client.post(f"{DRAFTS}/{draft_id}/send")
        resp2 = client.post(f"{DRAFTS}/{draft_id}/send")
        assert resp2.status_code == 409
    finally:
        app.dependency_overrides.pop(get_mail_provider, None)


def test_send_draft_provider_error(client: TestClient, lead_id: str) -> None:
    from app.services.mail_providers.base import ProviderError

    r = client.post(DRAFTS, json={"lead_id": lead_id, "subject": "Err test", "body": "x"})
    draft_id = r.json()["id"]

    provider = MagicMock()
    provider.send_email.side_effect = ProviderError("Graph is down")
    app.dependency_overrides[get_mail_provider] = lambda: provider
    try:
        resp = client.post(f"{DRAFTS}/{draft_id}/send")
        assert resp.status_code == 502
    finally:
        app.dependency_overrides.pop(get_mail_provider, None)


# ---------------------------------------------------------------------------
# Messages read API
# ---------------------------------------------------------------------------


def test_list_messages(client: TestClient, lead_id: str) -> None:
    r = client.post(DRAFTS, json={"lead_id": lead_id, "subject": "Msg list", "body": "x"})
    draft_id = r.json()["id"]

    provider = _mock_provider()
    app.dependency_overrides[get_mail_provider] = lambda: provider
    try:
        send_resp = client.post(f"{DRAFTS}/{draft_id}/send").json()
        msg_id = send_resp["message_id"]

        resp = client.get(MESSAGES)
        assert resp.status_code == 200
        body = resp.json()
        assert body["total"] >= 1
        assert msg_id in [m["id"] for m in body["items"]]
    finally:
        app.dependency_overrides.pop(get_mail_provider, None)


def test_list_messages_filter_by_lead(client: TestClient, lead_id: str) -> None:
    resp = client.get(MESSAGES, params={"lead_id": lead_id})
    assert resp.status_code == 200
    body = resp.json()
    assert all(m["lead_id"] == lead_id for m in body["items"])


def test_get_message_not_found(client: TestClient) -> None:
    assert client.get(f"{MESSAGES}/no-such-id").status_code == 404
