"""
Tests for Task 11: source-aware discovery provider routing.

Coverage:
  1.  GET /discovery/sources returns all supported source types
  2.  Supported sources response includes display_name, description, active flag
  3.  Create search with source_type=mock succeeds
  4.  Create search with source_type=manual_curated succeeds
  5.  Create search with source_type=seed_list succeeds
  6.  Create search with unsupported source_type returns 422
  7.  Run search with mock provider returns mock candidate names
  8.  Run search with manual_curated provider returns manual_curated candidate names
  9.  Run search with seed_list provider returns seed_list candidate names
  10. mock and manual_curated results are distinct (routing is actually different)
  11. mock and seed_list results are distinct
  12. source_type exposed in search responses
  13. Review still works after routing refactor
  14. Promote still works after routing refactor (mock source)
  15. Promote still works after routing refactor (manual_curated source)
  16. EventLog discovery.provider_selected written on run
  17. EventLog discovery.unsupported_source_rejected written on bad source_type
  18. Provider registry returns correct provider class per source_type
  19. Provider registry raises cleanly for unknown source_type
"""
import pytest
from fastapi.testclient import TestClient

from app.main import app

DISCOVERY = "/api/v1/discovery"
SEARCHES = f"{DISCOVERY}/searches"
RESULTS = f"{DISCOVERY}/results"
SOURCES = f"{DISCOVERY}/sources"
CAMPAIGNS = "/api/v1/campaigns"
LEADS = "/api/v1/leads"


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
    r = client.post(CAMPAIGNS, json={"name": "Routing Test Campaign", "status": "active"})
    assert r.status_code == 201
    return r.json()["id"]


def _create_and_run(client: TestClient, source_type: str, **kwargs) -> tuple[str, list[dict]]:
    """Helper: create search + run + return (search_id, results)."""
    r = client.post(SEARCHES, json={"query_name": f"RT-{source_type}", "source_type": source_type, **kwargs})
    assert r.status_code == 201, r.text
    search_id = r.json()["id"]

    run = client.post(f"{SEARCHES}/{search_id}/run")
    assert run.status_code == 200, run.text

    results_r = client.get(f"{SEARCHES}/{search_id}/results")
    assert results_r.status_code == 200
    items = results_r.json()["items"]
    return search_id, items


# ------------------------------------------------------------------
# Test 1: /sources returns all supported types
# ------------------------------------------------------------------


def test_list_sources_returns_all_supported(client: TestClient):
    r = client.get(SOURCES)
    assert r.status_code == 200
    body = r.json()
    source_types = {item["source_type"] for item in body}
    assert source_types == {"mock", "manual_curated", "seed_list"}


# ------------------------------------------------------------------
# Test 2: Sources response structure
# ------------------------------------------------------------------


def test_sources_response_structure(client: TestClient):
    r = client.get(SOURCES)
    assert r.status_code == 200
    for item in r.json():
        assert "source_type" in item
        assert "display_name" in item
        assert "description" in item
        assert "active" in item
        assert item["active"] is True


# ------------------------------------------------------------------
# Test 3: Create with mock succeeds
# ------------------------------------------------------------------


def test_create_search_mock_source(client: TestClient):
    r = client.post(SEARCHES, json={"query_name": "Mock Test", "source_type": "mock"})
    assert r.status_code == 201
    assert r.json()["source_type"] == "mock"


# ------------------------------------------------------------------
# Test 4: Create with manual_curated succeeds
# ------------------------------------------------------------------


def test_create_search_manual_curated_source(client: TestClient):
    r = client.post(SEARCHES, json={"query_name": "MC Test", "source_type": "manual_curated"})
    assert r.status_code == 201
    assert r.json()["source_type"] == "manual_curated"


# ------------------------------------------------------------------
# Test 5: Create with seed_list succeeds
# ------------------------------------------------------------------


def test_create_search_seed_list_source(client: TestClient):
    r = client.post(SEARCHES, json={"query_name": "SL Test", "source_type": "seed_list"})
    assert r.status_code == 201
    assert r.json()["source_type"] == "seed_list"


# ------------------------------------------------------------------
# Test 6: Unsupported source_type → 422
# ------------------------------------------------------------------


def test_create_search_unsupported_source_returns_422(client: TestClient):
    r = client.post(SEARCHES, json={"query_name": "Bad Source", "source_type": "crunchbase_live"})
    assert r.status_code == 422
    assert "crunchbase_live" in r.json()["detail"]


# ------------------------------------------------------------------
# Test 7: Run with mock produces mock candidates
# ------------------------------------------------------------------


def test_run_search_mock_returns_mock_names(client: TestClient):
    _, items = _create_and_run(client, "mock")
    names = {item["investor_name"] for item in items}
    # Mock provider has: Acme Ventures, Horizon Capital, MENA Growth Fund, etc.
    assert "Acme Ventures" in names


# ------------------------------------------------------------------
# Test 8: Run with manual_curated produces manual_curated candidates
# ------------------------------------------------------------------


def test_run_search_manual_curated_returns_manual_names(client: TestClient):
    _, items = _create_and_run(client, "manual_curated")
    names = {item["investor_name"] for item in items}
    # manual_curated has: Silk Road Ventures, Bosphorus Capital, etc.
    assert "Silk Road Ventures" in names


# ------------------------------------------------------------------
# Test 9: Run with seed_list produces seed_list candidates
# ------------------------------------------------------------------


def test_run_search_seed_list_returns_seed_names(client: TestClient):
    _, items = _create_and_run(client, "seed_list")
    names = {item["investor_name"] for item in items}
    # seed_list has: Gulf Innovation Fund, Steppe Capital Partners, etc.
    assert "Gulf Innovation Fund" in names


# ------------------------------------------------------------------
# Test 10: mock and manual_curated results are distinct
# ------------------------------------------------------------------


def test_mock_and_manual_curated_results_are_distinct(client: TestClient):
    _, mock_items = _create_and_run(client, "mock")
    _, mc_items = _create_and_run(client, "manual_curated")
    mock_names = {item["investor_name"] for item in mock_items}
    mc_names = {item["investor_name"] for item in mc_items}
    # They should be completely different datasets
    assert mock_names.isdisjoint(mc_names), f"Overlap: {mock_names & mc_names}"


# ------------------------------------------------------------------
# Test 11: mock and seed_list results are distinct
# ------------------------------------------------------------------


def test_mock_and_seed_list_results_are_distinct(client: TestClient):
    _, mock_items = _create_and_run(client, "mock")
    _, sl_items = _create_and_run(client, "seed_list")
    mock_names = {item["investor_name"] for item in mock_items}
    sl_names = {item["investor_name"] for item in sl_items}
    assert mock_names.isdisjoint(sl_names), f"Overlap: {mock_names & sl_names}"


# ------------------------------------------------------------------
# Test 12: source_type is visible in search responses
# ------------------------------------------------------------------


def test_source_type_visible_in_search_response(client: TestClient):
    r = client.post(SEARCHES, json={"query_name": "ST Visibility", "source_type": "seed_list"})
    assert r.status_code == 201
    search_id = r.json()["id"]

    # In create response
    assert r.json()["source_type"] == "seed_list"

    # In get response
    get_r = client.get(f"{SEARCHES}/{search_id}")
    assert get_r.json()["source_type"] == "seed_list"

    # In list response
    list_r = client.get(SEARCHES)
    found = next((s for s in list_r.json()["items"] if s["id"] == search_id), None)
    assert found is not None
    assert found["source_type"] == "seed_list"


# ------------------------------------------------------------------
# Test 13: Review still works after routing refactor
# ------------------------------------------------------------------


def test_review_works_after_routing(client: TestClient):
    _, items = _create_and_run(client, "manual_curated")
    result_id = items[0]["id"]

    r = client.patch(f"{RESULTS}/{result_id}", json={"review_status": "shortlisted"})
    assert r.status_code == 200
    assert r.json()["review_status"] == "shortlisted"


# ------------------------------------------------------------------
# Test 14: Promote works after routing (mock source)
# ------------------------------------------------------------------


def test_promote_works_mock_source(client: TestClient):
    _, items = _create_and_run(client, "mock", region="US")
    result_id = items[0]["id"]

    r = client.post(f"{RESULTS}/{result_id}/promote")
    assert r.status_code == 200
    body = r.json()
    assert body["investor_status"] in ("created", "duplicate")
    assert body["investor_id"] is not None


# ------------------------------------------------------------------
# Test 15: Promote works after routing (manual_curated source)
# ------------------------------------------------------------------


def test_promote_works_manual_curated_source(client: TestClient, campaign_id: str):
    _, items = _create_and_run(
        client,
        "manual_curated",
        region="Europe",
        campaign_id=campaign_id,
    )
    result_id = items[0]["id"]

    r = client.post(f"{RESULTS}/{result_id}/promote")
    assert r.status_code == 200
    body = r.json()
    assert body["investor_status"] in ("created", "duplicate")
    assert body["campaign_id"] == campaign_id


# ------------------------------------------------------------------
# Test 16: EventLog discovery.provider_selected written on run
# ------------------------------------------------------------------


def test_event_log_provider_selected(client: TestClient):
    from app.models.event_log import EventLog

    r = client.post(SEARCHES, json={"query_name": "EVT Provider", "source_type": "seed_list"})
    search_id = r.json()["id"]
    client.post(f"{SEARCHES}/{search_id}/run")

    db = _test_db()
    try:
        log = (
            db.query(EventLog)
            .filter(
                EventLog.entity_type == "discovery_search",
                EventLog.entity_id == search_id,
                EventLog.action == "discovery.provider_selected",
            )
            .first()
        )
        assert log is not None
        assert log.payload_json["source_type"] == "seed_list"
    finally:
        db.close()


# ------------------------------------------------------------------
# Test 17: EventLog discovery.unsupported_source_rejected written
# ------------------------------------------------------------------


def test_event_log_unsupported_source_rejected(client: TestClient):
    from app.models.event_log import EventLog

    client.post(SEARCHES, json={"query_name": "Bad Source EVT", "source_type": "nonexistent_xyz"})

    db = _test_db()
    try:
        log = (
            db.query(EventLog)
            .filter(
                EventLog.action == "discovery.unsupported_source_rejected",
            )
            .order_by(EventLog.created_at.desc())
            .first()
        )
        assert log is not None
        assert log.payload_json["source_type"] == "nonexistent_xyz"
    finally:
        db.close()


# ------------------------------------------------------------------
# Test 18: Provider registry returns correct class per source_type
# ------------------------------------------------------------------


def test_provider_registry_returns_correct_class():
    from app.services.discovery_providers.manual_curated_provider import ManualCuratedProvider
    from app.services.discovery_providers.mock_provider import MockDiscoveryProvider
    from app.services.discovery_providers.registry import ProviderRegistry
    from app.services.discovery_providers.seed_list_provider import SeedListProvider

    registry = ProviderRegistry()
    assert isinstance(registry.get("mock"), MockDiscoveryProvider)
    assert isinstance(registry.get("manual_curated"), ManualCuratedProvider)
    assert isinstance(registry.get("seed_list"), SeedListProvider)


# ------------------------------------------------------------------
# Test 19: Provider registry raises ValueError for unknown source_type
# ------------------------------------------------------------------


def test_provider_registry_raises_for_unknown():
    from app.services.discovery_providers.registry import ProviderRegistry

    registry = ProviderRegistry()
    with pytest.raises(ValueError, match="Unsupported source_type"):
        registry.get("does_not_exist")
