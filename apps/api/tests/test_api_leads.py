"""API tests for /api/v1/leads"""
import pytest
from fastapi.testclient import TestClient

CAMPAIGNS = "/api/v1/campaigns"
INVESTORS = "/api/v1/investors"
LEADS = "/api/v1/leads"


@pytest.fixture(scope="module")
def campaign_id(client: TestClient) -> str:  # type: ignore[return]
    r = client.post(CAMPAIGNS, json={"name": "Lead Test Campaign", "status": "active"})
    cid = r.json()["id"]
    yield cid
    # Will fail if leads still exist — that's intentional; tests should clean up.
    client.delete(f"{CAMPAIGNS}/{cid}")


@pytest.fixture(scope="module")
def investor_id(client: TestClient) -> str:  # type: ignore[return]
    r = client.post(INVESTORS, json={"investor_name": "Lead Test Investor"})
    iid = r.json()["id"]
    yield iid
    client.delete(f"{INVESTORS}/{iid}")


@pytest.fixture
def lead(client: TestClient, campaign_id: str, investor_id: str):
    resp = client.post(
        LEADS,
        json={
            "campaign_id": campaign_id,
            "investor_id": investor_id,
            "fit_score": 0.9,
            "fit_reason": "Perfect match",
            "status": "new",
            "owner": "alice",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    yield data
    client.delete(f"{LEADS}/{data['id']}")


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------


def test_create_lead(client: TestClient, campaign_id: str, investor_id: str) -> None:
    resp = client.post(
        LEADS, json={"campaign_id": campaign_id, "investor_id": investor_id}
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["campaign_id"] == campaign_id
    assert body["investor_id"] == investor_id
    assert body["status"] == "new"
    # nested refs should be present
    assert body["campaign"]["id"] == campaign_id
    assert body["investor"]["id"] == investor_id
    client.delete(f"{LEADS}/{body['id']}")


def test_create_lead_invalid_campaign(client: TestClient, investor_id: str) -> None:
    resp = client.post(
        LEADS, json={"campaign_id": "nonexistent", "investor_id": investor_id}
    )
    assert resp.status_code == 422


def test_create_lead_invalid_investor(client: TestClient, campaign_id: str) -> None:
    resp = client.post(
        LEADS, json={"campaign_id": campaign_id, "investor_id": "nonexistent"}
    )
    assert resp.status_code == 422


# ---------------------------------------------------------------------------
# Get
# ---------------------------------------------------------------------------


def test_get_lead(client: TestClient, lead: dict) -> None:
    resp = client.get(f"{LEADS}/{lead['id']}")
    assert resp.status_code == 200
    body = resp.json()
    assert body["id"] == lead["id"]
    assert body["campaign"] is not None
    assert body["investor"] is not None


def test_get_lead_not_found(client: TestClient) -> None:
    resp = client.get(f"{LEADS}/no-such-id")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# List + filters
# ---------------------------------------------------------------------------


def test_list_leads(client: TestClient, lead: dict) -> None:
    resp = client.get(LEADS)
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] >= 1
    assert lead["id"] in [l["id"] for l in body["items"]]


def test_filter_by_campaign_id(client: TestClient, lead: dict, campaign_id: str) -> None:
    resp = client.get(LEADS, params={"campaign_id": campaign_id})
    body = resp.json()
    assert all(l["campaign_id"] == campaign_id for l in body["items"])
    assert lead["id"] in [l["id"] for l in body["items"]]


def test_filter_by_investor_id(client: TestClient, lead: dict, investor_id: str) -> None:
    resp = client.get(LEADS, params={"investor_id": investor_id})
    body = resp.json()
    assert all(l["investor_id"] == investor_id for l in body["items"])


def test_filter_by_status(client: TestClient, lead: dict) -> None:
    resp = client.get(LEADS, params={"status": "new"})
    body = resp.json()
    assert all(l["status"] == "new" for l in body["items"])


def test_filter_by_owner(client: TestClient, lead: dict) -> None:
    resp = client.get(LEADS, params={"owner": "alice"})
    body = resp.json()
    assert all(l["owner"] == "alice" for l in body["items"])


def test_list_leads_pagination(client: TestClient, campaign_id: str, investor_id: str) -> None:
    ids = []
    for _ in range(3):
        r = client.post(
            LEADS, json={"campaign_id": campaign_id, "investor_id": investor_id}
        )
        ids.append(r.json()["id"])

    page1 = client.get(LEADS, params={"limit": 2, "offset": 0}).json()
    page2 = client.get(LEADS, params={"limit": 2, "offset": 2}).json()
    assert len(page1["items"]) == 2
    p1_ids = {l["id"] for l in page1["items"]}
    p2_ids = {l["id"] for l in page2["items"]}
    assert p1_ids.isdisjoint(p2_ids)

    for lid in ids:
        client.delete(f"{LEADS}/{lid}")


# ---------------------------------------------------------------------------
# Update
# ---------------------------------------------------------------------------


def test_patch_lead(client: TestClient, lead: dict) -> None:
    resp = client.patch(
        f"{LEADS}/{lead['id']}",
        json={"status": "contacted", "owner": "bob"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "contacted"
    assert body["owner"] == "bob"
    # nested refs should still be present
    assert body["campaign"] is not None
    assert body["investor"] is not None


def test_patch_lead_not_found(client: TestClient) -> None:
    resp = client.patch(f"{LEADS}/ghost", json={"status": "contacted"})
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Delete
# ---------------------------------------------------------------------------


def test_delete_lead(client: TestClient, campaign_id: str, investor_id: str) -> None:
    r = client.post(LEADS, json={"campaign_id": campaign_id, "investor_id": investor_id})
    lid = r.json()["id"]
    resp = client.delete(f"{LEADS}/{lid}")
    assert resp.status_code == 204
    assert client.get(f"{LEADS}/{lid}").status_code == 404


def test_delete_lead_not_found(client: TestClient) -> None:
    resp = client.delete(f"{LEADS}/ghost")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# FK constraint on campaign/investor delete
# ---------------------------------------------------------------------------


def test_cannot_delete_campaign_with_leads(
    client: TestClient, campaign_id: str, investor_id: str
) -> None:
    r = client.post(LEADS, json={"campaign_id": campaign_id, "investor_id": investor_id})
    lid = r.json()["id"]
    resp = client.delete(f"{CAMPAIGNS}/{campaign_id}")
    assert resp.status_code == 409
    # cleanup
    client.delete(f"{LEADS}/{lid}")


def test_cannot_delete_investor_with_leads(
    client: TestClient, campaign_id: str, investor_id: str
) -> None:
    r = client.post(LEADS, json={"campaign_id": campaign_id, "investor_id": investor_id})
    lid = r.json()["id"]
    resp = client.delete(f"{INVESTORS}/{investor_id}")
    assert resp.status_code == 409
    # cleanup
    client.delete(f"{LEADS}/{lid}")
