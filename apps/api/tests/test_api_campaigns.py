"""API tests for /api/v1/campaigns"""
import pytest
from fastapi.testclient import TestClient

BASE = "/api/v1/campaigns"


@pytest.fixture
def campaign(client: TestClient):
    resp = client.post(BASE, json={"name": "EU Seed", "status": "active", "region": "Europe"})
    assert resp.status_code == 201
    data = resp.json()
    yield data
    client.delete(f"{BASE}/{data['id']}")


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------


def test_create_campaign_minimal(client: TestClient) -> None:
    resp = client.post(BASE, json={"name": "Minimal"})
    assert resp.status_code == 201
    body = resp.json()
    assert body["name"] == "Minimal"
    assert body["status"] == "draft"
    assert body["send_cap_daily"] == 10
    assert "id" in body
    assert "created_at" in body
    # cleanup
    client.delete(f"{BASE}/{body['id']}")


def test_create_campaign_full(client: TestClient) -> None:
    payload = {
        "name": "Series A US",
        "region": "North America",
        "country": "US",
        "stage": "series_a",
        "thesis": "B2B SaaS only",
        "status": "draft",
        "send_cap_daily": 20,
    }
    resp = client.post(BASE, json=payload)
    assert resp.status_code == 201
    body = resp.json()
    assert body["country"] == "US"
    assert body["send_cap_daily"] == 20
    client.delete(f"{BASE}/{body['id']}")


def test_create_campaign_invalid_send_cap(client: TestClient) -> None:
    resp = client.post(BASE, json={"name": "Bad", "send_cap_daily": 0})
    assert resp.status_code == 422


# ---------------------------------------------------------------------------
# Get
# ---------------------------------------------------------------------------


def test_get_campaign(client: TestClient, campaign: dict) -> None:
    resp = client.get(f"{BASE}/{campaign['id']}")
    assert resp.status_code == 200
    assert resp.json()["id"] == campaign["id"]


def test_get_campaign_not_found(client: TestClient) -> None:
    resp = client.get(f"{BASE}/nonexistent-id")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# List
# ---------------------------------------------------------------------------


def test_list_campaigns_returns_items(client: TestClient, campaign: dict) -> None:
    resp = client.get(BASE)
    assert resp.status_code == 200
    body = resp.json()
    assert "items" in body
    assert "total" in body
    assert body["total"] >= 1
    ids = [c["id"] for c in body["items"]]
    assert campaign["id"] in ids


def test_list_campaigns_filter_status(client: TestClient, campaign: dict) -> None:
    resp = client.get(BASE, params={"status": "active"})
    assert resp.status_code == 200
    body = resp.json()
    assert all(c["status"] == "active" for c in body["items"])


def test_list_campaigns_filter_region(client: TestClient, campaign: dict) -> None:
    resp = client.get(BASE, params={"region": "Europe"})
    body = resp.json()
    assert all(c["region"] == "Europe" for c in body["items"])


def test_list_campaigns_pagination(client: TestClient) -> None:
    # Create 3 campaigns to have a predictable set
    ids = []
    for i in range(3):
        r = client.post(BASE, json={"name": f"Pag Campaign {i}"})
        ids.append(r.json()["id"])

    page1 = client.get(BASE, params={"limit": 2, "offset": 0}).json()
    page2 = client.get(BASE, params={"limit": 2, "offset": 2}).json()

    assert len(page1["items"]) == 2
    assert page1["limit"] == 2
    assert page1["offset"] == 0
    # page2 should have different items
    p1_ids = {c["id"] for c in page1["items"]}
    p2_ids = {c["id"] for c in page2["items"]}
    assert p1_ids.isdisjoint(p2_ids)

    for cid in ids:
        client.delete(f"{BASE}/{cid}")


# ---------------------------------------------------------------------------
# Update
# ---------------------------------------------------------------------------


def test_patch_campaign(client: TestClient, campaign: dict) -> None:
    resp = client.patch(f"{BASE}/{campaign['id']}", json={"status": "paused", "send_cap_daily": 3})
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "paused"
    assert body["send_cap_daily"] == 3
    # unchanged field stays
    assert body["region"] == "Europe"


def test_patch_campaign_not_found(client: TestClient) -> None:
    resp = client.patch(f"{BASE}/no-such-id", json={"status": "active"})
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Delete
# ---------------------------------------------------------------------------


def test_delete_campaign(client: TestClient) -> None:
    r = client.post(BASE, json={"name": "To Delete"})
    cid = r.json()["id"]
    resp = client.delete(f"{BASE}/{cid}")
    assert resp.status_code == 204
    assert client.get(f"{BASE}/{cid}").status_code == 404


def test_delete_campaign_not_found(client: TestClient) -> None:
    resp = client.delete(f"{BASE}/ghost")
    assert resp.status_code == 404
