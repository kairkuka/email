"""API tests for /api/v1/investors"""
import pytest
from fastapi.testclient import TestClient

BASE = "/api/v1/investors"


@pytest.fixture
def investor(client: TestClient):
    resp = client.post(
        BASE,
        json={
            "investor_name": "Nordic Ventures",
            "person_name": "Lars Eriksson",
            "country": "SE",
            "region": "Europe",
            "contact_email": "lars@nordic.vc",
            "contact_confidence": "high",
            "source": "linkedin",
            "thesis_tags": ["b2b-saas", "climate"],
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    yield data
    client.delete(f"{BASE}/{data['id']}")


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------


def test_create_investor_minimal(client: TestClient) -> None:
    resp = client.post(BASE, json={"investor_name": "Minimal VC"})
    assert resp.status_code == 201
    body = resp.json()
    assert body["investor_name"] == "Minimal VC"
    assert body["thesis_tags"] is None
    client.delete(f"{BASE}/{body['id']}")


def test_create_investor_with_tags(client: TestClient, investor: dict) -> None:
    assert investor["thesis_tags"] == ["b2b-saas", "climate"]


def test_create_investor_missing_name(client: TestClient) -> None:
    resp = client.post(BASE, json={"person_name": "No Firm"})
    assert resp.status_code == 422


# ---------------------------------------------------------------------------
# Get
# ---------------------------------------------------------------------------


def test_get_investor(client: TestClient, investor: dict) -> None:
    resp = client.get(f"{BASE}/{investor['id']}")
    assert resp.status_code == 200
    assert resp.json()["investor_name"] == "Nordic Ventures"


def test_get_investor_not_found(client: TestClient) -> None:
    resp = client.get(f"{BASE}/no-such-id")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# List + filters
# ---------------------------------------------------------------------------


def test_list_investors(client: TestClient, investor: dict) -> None:
    resp = client.get(BASE)
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] >= 1
    ids = [i["id"] for i in body["items"]]
    assert investor["id"] in ids


def test_filter_by_country(client: TestClient, investor: dict) -> None:
    resp = client.get(BASE, params={"country": "SE"})
    body = resp.json()
    assert all(i["country"] == "SE" for i in body["items"])
    assert investor["id"] in [i["id"] for i in body["items"]]


def test_filter_by_region(client: TestClient, investor: dict) -> None:
    resp = client.get(BASE, params={"region": "Europe"})
    body = resp.json()
    assert all(i["region"] == "Europe" for i in body["items"])


def test_filter_by_contact_confidence(client: TestClient, investor: dict) -> None:
    resp = client.get(BASE, params={"contact_confidence": "high"})
    body = resp.json()
    assert all(i["contact_confidence"] == "high" for i in body["items"])


def test_filter_investor_name_search(client: TestClient, investor: dict) -> None:
    resp = client.get(BASE, params={"investor_name": "Nordic"})
    body = resp.json()
    assert body["total"] >= 1
    assert all("nordic" in i["investor_name"].lower() for i in body["items"])


def test_filter_person_name_search(client: TestClient, investor: dict) -> None:
    resp = client.get(BASE, params={"person_name": "Lars"})
    body = resp.json()
    assert body["total"] >= 1


def test_list_investors_pagination(client: TestClient) -> None:
    ids = []
    for i in range(3):
        r = client.post(BASE, json={"investor_name": f"Pag VC {i}"})
        ids.append(r.json()["id"])

    page1 = client.get(BASE, params={"limit": 2, "offset": 0}).json()
    assert len(page1["items"]) == 2

    for iid in ids:
        client.delete(f"{BASE}/{iid}")


# ---------------------------------------------------------------------------
# Update
# ---------------------------------------------------------------------------


def test_patch_investor(client: TestClient, investor: dict) -> None:
    resp = client.patch(
        f"{BASE}/{investor['id']}",
        json={"contact_confidence": "medium", "notes": "Follow up in Q3"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["contact_confidence"] == "medium"
    assert body["notes"] == "Follow up in Q3"
    # unchanged field stays
    assert body["investor_name"] == "Nordic Ventures"


def test_patch_investor_not_found(client: TestClient) -> None:
    resp = client.patch(f"{BASE}/ghost", json={"notes": "x"})
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Delete
# ---------------------------------------------------------------------------


def test_delete_investor(client: TestClient) -> None:
    r = client.post(BASE, json={"investor_name": "To Delete VC"})
    iid = r.json()["id"]
    resp = client.delete(f"{BASE}/{iid}")
    assert resp.status_code == 204
    assert client.get(f"{BASE}/{iid}").status_code == 404


def test_delete_investor_not_found(client: TestClient) -> None:
    resp = client.delete(f"{BASE}/ghost")
    assert resp.status_code == 404
