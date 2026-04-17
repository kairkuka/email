"""
Tests for Task 10: investor discovery search, review, and promotion workflow.

Coverage:
  1.  Create search returns 201 with correct fields
  2.  Run search with mock provider persists results
  3.  Run search updates result_count
  4.  Running search again skips already-stored results (dedup)
  5.  List searches returns created search
  6.  Get search by ID returns correct search
  7.  Get unknown search returns 404
  8.  List results for a search returns all results
  9.  List results filters by review_status
  10. List results filters by region
  11. Patch result review_status to shortlisted
  12. Patch result review_status to rejected
  13. Patch unknown result returns 404
  14. Promote result creates new Investor
  15. Promote result deduplicates existing Investor
  16. Promote result with campaign_id creates Lead with status "sourced"
  17. Promoted result review_status updated to "promoted"
  18. Bulk promote-selected creates multiple Investors
  19. Bulk promote skips unknown result IDs
  20. EventLog entries written for search_created, search_run, result_reviewed, result_promoted
"""
import pytest
from fastapi.testclient import TestClient

from app.main import app

DISCOVERY = "/api/v1/discovery"
SEARCHES = f"{DISCOVERY}/searches"
RESULTS = f"{DISCOVERY}/results"
CAMPAIGNS = "/api/v1/campaigns"
INVESTORS = "/api/v1/investors"
LEADS = "/api/v1/leads"

_DISCOVERY_EMAIL_PREFIX = "disc-test"


def _test_db():
    from app.db.session import get_db
    from app.main import app as _app

    override_fn = _app.dependency_overrides.get(get_db, get_db)
    return next(override_fn())


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="module")
def campaign_id(client: TestClient):
    r = client.post(CAMPAIGNS, json={"name": "Discovery Test Campaign", "status": "active"})
    assert r.status_code == 201
    return r.json()["id"]


def _create_search(client: TestClient, **kwargs) -> dict:
    payload = {"query_name": "Test Search", "source_type": "mock", **kwargs}
    r = client.post(SEARCHES, json=payload)
    assert r.status_code == 201
    return r.json()


def _run_search(client: TestClient, search_id: str) -> dict:
    r = client.post(f"{SEARCHES}/{search_id}/run")
    assert r.status_code == 200
    return r.json()


# ------------------------------------------------------------------
# Test 1: Create search
# ------------------------------------------------------------------


def test_create_search(client: TestClient):
    data = _create_search(client, query_name="MENA Discovery", region="MENA")
    assert data["query_name"] == "MENA Discovery"
    assert data["region"] == "MENA"
    assert data["status"] == "pending"
    assert data["result_count"] == 0
    assert data["source_type"] == "mock"
    assert "id" in data


# ------------------------------------------------------------------
# Test 2: Run search persists results
# ------------------------------------------------------------------


def test_run_search_persists_results(client: TestClient):
    data = _create_search(client, query_name="Run Persists Test")
    search_id = data["id"]

    run = _run_search(client, search_id)
    assert run["status"] == "completed"
    assert run["new_results"] > 0
    assert run["search_id"] == search_id

    # Verify results are retrievable
    r = client.get(f"{SEARCHES}/{search_id}/results")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == run["new_results"]
    assert len(body["items"]) == run["new_results"]


# ------------------------------------------------------------------
# Test 3: Run search updates result_count
# ------------------------------------------------------------------


def test_run_search_updates_result_count(client: TestClient):
    data = _create_search(client, query_name="Count Test")
    search_id = data["id"]

    run = _run_search(client, search_id)

    search = client.get(f"{SEARCHES}/{search_id}").json()
    assert search["result_count"] == run["new_results"]


# ------------------------------------------------------------------
# Test 4: Running same search again skips duplicates
# ------------------------------------------------------------------


def test_run_search_skips_duplicate_results(client: TestClient):
    data = _create_search(client, query_name="Dedup Run Test")
    search_id = data["id"]

    run1 = _run_search(client, search_id)
    assert run1["new_results"] > 0

    run2 = _run_search(client, search_id)
    assert run2["new_results"] == 0
    assert run2["duplicate_results"] == run1["new_results"]


# ------------------------------------------------------------------
# Test 5: List searches
# ------------------------------------------------------------------


def test_list_searches(client: TestClient):
    data = _create_search(client, query_name="List Search Test")
    r = client.get(SEARCHES)
    assert r.status_code == 200
    ids = [s["id"] for s in r.json()["items"]]
    assert data["id"] in ids


# ------------------------------------------------------------------
# Test 6: Get search by ID
# ------------------------------------------------------------------


def test_get_search(client: TestClient):
    data = _create_search(client, query_name="Get By ID Test")
    r = client.get(f"{SEARCHES}/{data['id']}")
    assert r.status_code == 200
    assert r.json()["id"] == data["id"]


# ------------------------------------------------------------------
# Test 7: Get unknown search returns 404
# ------------------------------------------------------------------


def test_get_search_not_found(client: TestClient):
    r = client.get(f"{SEARCHES}/nonexistent-id")
    assert r.status_code == 404


# ------------------------------------------------------------------
# Test 8: List results for a search
# ------------------------------------------------------------------


def test_list_results(client: TestClient):
    data = _create_search(client, query_name="List Results Test")
    search_id = data["id"]
    run = _run_search(client, search_id)

    r = client.get(f"{SEARCHES}/{search_id}/results")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == run["new_results"]
    assert all(item["review_status"] == "new" for item in body["items"])
    assert all(item["search_id"] == search_id for item in body["items"])


# ------------------------------------------------------------------
# Test 9: List results filters by review_status
# ------------------------------------------------------------------


def test_list_results_filter_by_review_status(client: TestClient):
    data = _create_search(client, query_name="Filter Status Test")
    search_id = data["id"]
    _run_search(client, search_id)

    # Shortlist the first result
    results = client.get(f"{SEARCHES}/{search_id}/results").json()["items"]
    first_id = results[0]["id"]
    client.patch(f"{RESULTS}/{first_id}", json={"review_status": "shortlisted"})

    r = client.get(f"{SEARCHES}/{search_id}/results?review_status=shortlisted")
    assert r.status_code == 200
    filtered = r.json()
    assert filtered["total"] == 1
    assert filtered["items"][0]["id"] == first_id


# ------------------------------------------------------------------
# Test 10: List results filters by region
# ------------------------------------------------------------------


def test_list_results_filter_by_region(client: TestClient):
    data = _create_search(client, query_name="Filter Region Test")
    search_id = data["id"]
    _run_search(client, search_id)

    r = client.get(f"{SEARCHES}/{search_id}/results?region=MENA")
    assert r.status_code == 200
    body = r.json()
    assert all(item["region"] == "MENA" for item in body["items"])


# ------------------------------------------------------------------
# Test 11: Patch review_status to shortlisted
# ------------------------------------------------------------------


def test_patch_review_status_shortlisted(client: TestClient):
    data = _create_search(client, query_name="Shortlist Test")
    search_id = data["id"]
    _run_search(client, search_id)
    results = client.get(f"{SEARCHES}/{search_id}/results").json()["items"]
    result_id = results[0]["id"]

    r = client.patch(f"{RESULTS}/{result_id}", json={"review_status": "shortlisted"})
    assert r.status_code == 200
    assert r.json()["review_status"] == "shortlisted"


# ------------------------------------------------------------------
# Test 12: Patch review_status to rejected
# ------------------------------------------------------------------


def test_patch_review_status_rejected(client: TestClient):
    data = _create_search(client, query_name="Reject Test")
    search_id = data["id"]
    _run_search(client, search_id)
    results = client.get(f"{SEARCHES}/{search_id}/results").json()["items"]
    result_id = results[0]["id"]

    r = client.patch(f"{RESULTS}/{result_id}", json={"review_status": "rejected"})
    assert r.status_code == 200
    assert r.json()["review_status"] == "rejected"


# ------------------------------------------------------------------
# Test 13: Patch unknown result returns 404
# ------------------------------------------------------------------


def test_patch_result_not_found(client: TestClient):
    r = client.patch(f"{RESULTS}/nonexistent-id", json={"review_status": "shortlisted"})
    assert r.status_code == 404


# ------------------------------------------------------------------
# Test 14: Promote result creates new Investor
# ------------------------------------------------------------------


def test_promote_result_creates_investor(client: TestClient):
    data = _create_search(client, query_name="Promote Create Test", region="US")
    search_id = data["id"]
    _run_search(client, search_id)

    results = client.get(f"{SEARCHES}/{search_id}/results").json()["items"]
    result_id = results[0]["id"]

    r = client.post(f"{RESULTS}/{result_id}/promote")
    assert r.status_code == 200
    body = r.json()
    assert body["investor_status"] == "created"
    assert body["investor_id"] is not None
    assert body["result_id"] == result_id


# ------------------------------------------------------------------
# Test 15: Promote result deduplicates existing Investor
# ------------------------------------------------------------------


def test_promote_result_deduplicates(client: TestClient):
    data = _create_search(client, query_name="Promote Dedup Test", region="Europe")
    search_id = data["id"]
    _run_search(client, search_id)

    results = client.get(f"{SEARCHES}/{search_id}/results").json()["items"]
    result_id = results[0]["id"]

    # First promote — creates investor
    r1 = client.post(f"{RESULTS}/{result_id}/promote")
    assert r1.json()["investor_status"] == "created"

    # Second promote — should be duplicate (same discovery result, same investor)
    data2 = _create_search(client, query_name="Promote Dedup Test 2", region="Europe")
    _run_search(client, data2["id"])
    results2 = client.get(f"{SEARCHES}/{data2['id']}/results").json()["items"]
    result_id2 = results2[0]["id"]

    r2 = client.post(f"{RESULTS}/{result_id2}/promote")
    assert r2.status_code == 200
    assert r2.json()["investor_status"] == "duplicate"


# ------------------------------------------------------------------
# Test 16: Promote result with campaign_id creates Lead
# ------------------------------------------------------------------


def test_promote_result_with_campaign_creates_lead(client: TestClient, campaign_id: str):
    data = _create_search(
        client,
        query_name="Promote Lead Test",
        region="Central Asia",
        campaign_id=campaign_id,
    )
    search_id = data["id"]
    _run_search(client, search_id)

    results = client.get(f"{SEARCHES}/{search_id}/results").json()["items"]
    result_id = results[0]["id"]

    r = client.post(f"{RESULTS}/{result_id}/promote")
    assert r.status_code == 200
    body = r.json()
    assert body["lead_status"] == "created"
    assert body["lead_id"] is not None
    assert body["campaign_id"] == campaign_id

    # Verify lead has status "sourced"
    lead_r = client.get(f"{LEADS}/{body['lead_id']}")
    assert lead_r.json()["status"] == "sourced"


# ------------------------------------------------------------------
# Test 17: Promoted result review_status set to "promoted"
# ------------------------------------------------------------------


def test_promote_updates_review_status(client: TestClient):
    data = _create_search(client, query_name="Promote Status Test", region="Southeast Asia")
    search_id = data["id"]
    _run_search(client, search_id)

    results = client.get(f"{SEARCHES}/{search_id}/results").json()["items"]
    result_id = results[0]["id"]

    client.post(f"{RESULTS}/{result_id}/promote")

    result = client.get(f"{SEARCHES}/{search_id}/results").json()["items"]
    promoted = [r for r in result if r["id"] == result_id]
    assert promoted[0]["review_status"] == "promoted"


# ------------------------------------------------------------------
# Test 18: Bulk promote-selected creates multiple Investors
# ------------------------------------------------------------------


def test_bulk_promote_selected(client: TestClient):
    data = _create_search(client, query_name="Bulk Promote Test")
    search_id = data["id"]
    run = _run_search(client, search_id)
    assert run["new_results"] >= 2

    results = client.get(f"{SEARCHES}/{search_id}/results").json()["items"]
    result_ids = [r["id"] for r in results[:2]]

    r = client.post(
        f"{SEARCHES}/{search_id}/promote-selected",
        json={"result_ids": result_ids},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["requested"] == 2
    assert body["promoted"] == 2
    assert body["skipped"] == 0
    assert len(body["results"]) == 2
    assert all(res["investor_id"] is not None or res["investor_status"] in ("created", "duplicate") for res in body["results"])


# ------------------------------------------------------------------
# Test 19: Bulk promote skips unknown result IDs
# ------------------------------------------------------------------


def test_bulk_promote_skips_unknown_ids(client: TestClient):
    data = _create_search(client, query_name="Bulk Skip Test")
    search_id = data["id"]
    _run_search(client, search_id)

    results = client.get(f"{SEARCHES}/{search_id}/results").json()["items"]
    good_id = results[0]["id"]

    r = client.post(
        f"{SEARCHES}/{search_id}/promote-selected",
        json={"result_ids": [good_id, "nonexistent-id-xyz"]},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["requested"] == 2
    assert body["promoted"] == 1
    assert body["skipped"] == 1


# ------------------------------------------------------------------
# Test 20: EventLog entries written
# ------------------------------------------------------------------


def test_event_logs_written(client: TestClient):
    from app.models.event_log import EventLog

    data = _create_search(client, query_name="EventLog Test")
    search_id = data["id"]

    db = _test_db()
    try:
        # search_created
        log_created = (
            db.query(EventLog)
            .filter(
                EventLog.entity_type == "discovery_search",
                EventLog.entity_id == search_id,
                EventLog.action == "discovery.search_created",
            )
            .first()
        )
        assert log_created is not None

        # search_run
        _run_search(client, search_id)
        log_run = (
            db.query(EventLog)
            .filter(
                EventLog.entity_type == "discovery_search",
                EventLog.entity_id == search_id,
                EventLog.action == "discovery.search_run",
            )
            .first()
        )
        assert log_run is not None

        # result_reviewed
        results = client.get(f"{SEARCHES}/{search_id}/results").json()["items"]
        result_id = results[0]["id"]
        client.patch(f"{RESULTS}/{result_id}", json={"review_status": "shortlisted"})
        log_reviewed = (
            db.query(EventLog)
            .filter(
                EventLog.entity_type == "discovery_result",
                EventLog.entity_id == result_id,
                EventLog.action == "discovery.result_reviewed",
            )
            .first()
        )
        assert log_reviewed is not None

        # result_promoted
        client.post(f"{RESULTS}/{result_id}/promote")
        log_promoted = (
            db.query(EventLog)
            .filter(
                EventLog.entity_type == "discovery_result",
                EventLog.entity_id == result_id,
                EventLog.action == "discovery.result_promoted",
            )
            .first()
        )
        assert log_promoted is not None

    finally:
        db.close()
