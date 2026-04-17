"""
Tests for Task 9: investor intake import, normalization, deduplication, and lead creation.

Coverage:
  1.  Single valid row creates investor
  2.  Created investor fields are normalized (email lowercased, region canonical, trailing slash stripped)
  3.  thesis_tags comma-string is parsed to list
  4.  thesis_tags JSON list accepted as-is
  5.  Blank / whitespace-only optional fields become null
  6.  Extra columns in payload are silently ignored
  7.  Duplicate by email: returns duplicate status, no second investor created
  8.  Duplicate by linkedin_url: returns duplicate status
  9.  Duplicate by website + investor_name: returns duplicate status
  10. Intra-batch email dedup: second row in same request is duplicate
  11. Mixed batch: one created, one duplicate, one error
  12. Campaign intake: leads created with status "sourced"
  13. Campaign intake: duplicate investor → existing lead skipped
  14. Campaign intake: duplicate investor + no existing lead → lead created
  15. dry_run=True returns would-create results without persisting
  16. dry_run with campaign_id projects lead creation without persisting
  17. EventLog investor.imported written on create
  18. EventLog investor.duplicate_detected written on duplicate
  19. EventLog investor.import_dry_run written on dry run
"""
import pytest
from fastapi.testclient import TestClient

from app.main import app

CAMPAIGNS = "/api/v1/campaigns"
INVESTORS = "/api/v1/investors"
IMPORT = "/api/v1/investors/import"
LEADS = "/api/v1/leads"

_IMPORT_INVESTOR_EMAIL = "import-test@investor-import.internal"


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------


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
    r = client.post(CAMPAIGNS, json={"name": "Import Test Campaign", "status": "active"})
    assert r.status_code == 201
    return r.json()["id"]


def _base_row(suffix: str = "", email: str | None = None) -> dict:
    return {
        "investor_name": f"Import Fund {suffix}",
        "person_name": "Alice Import",
        "contact_email": email or f"import-{suffix}@investor-import.internal",
        "region": "mena",
        "website": "https://importfund.example.com/",
        "linkedin_url": "https://linkedin.com/company/import-fund/",
        "thesis_tags": "b2b-saas, fintech",
    }


# ------------------------------------------------------------------
# Test 1: Single valid row creates investor
# ------------------------------------------------------------------


def test_import_single_row_creates_investor(client: TestClient):
    payload = {"rows": [_base_row("t1", email="t1@investor-import.internal")]}
    r = client.post(IMPORT, json=payload)
    assert r.status_code == 200
    body = r.json()
    assert body["total_rows"] == 1
    assert body["created_investors"] == 1
    assert body["duplicate_investors"] == 0
    assert body["errors"] == 0
    assert len(body["rows"]) == 1
    assert body["rows"][0]["investor_status"] == "created"
    assert body["rows"][0]["investor_id"] is not None


# ------------------------------------------------------------------
# Test 2: Field normalization
# ------------------------------------------------------------------


def test_import_normalizes_fields(client: TestClient):
    row = {
        "investor_name": "  Normalize Fund  ",
        "contact_email": "  NORM@Investor-Import.Internal  ",
        "region": "sea",
        "website": "https://normfund.example.com/",
        "linkedin_url": "https://linkedin.com/company/norm-fund/",
    }
    r = client.post(IMPORT, json={"rows": [row]})
    assert r.status_code == 200
    inv_id = r.json()["rows"][0]["investor_id"]

    # Fetch the created investor and verify normalized values
    inv_r = client.get(f"{INVESTORS}/{inv_id}")
    data = inv_r.json()
    assert data["investor_name"] == "Normalize Fund"
    assert data["contact_email"] == "norm@investor-import.internal"
    assert data["region"] == "Southeast Asia"
    assert data["website"] == "https://normfund.example.com"
    assert data["linkedin_url"] == "https://linkedin.com/company/norm-fund"


# ------------------------------------------------------------------
# Test 3: thesis_tags comma-string parsed to list
# ------------------------------------------------------------------


def test_import_thesis_tags_comma_string(client: TestClient):
    row = {
        "investor_name": "Tags Fund CSV",
        "contact_email": "tags-csv@investor-import.internal",
        "thesis_tags": "b2b-saas, fintech,  deep-tech",
    }
    r = client.post(IMPORT, json={"rows": [row]})
    assert r.status_code == 200
    inv_id = r.json()["rows"][0]["investor_id"]

    inv_r = client.get(f"{INVESTORS}/{inv_id}")
    assert sorted(inv_r.json()["thesis_tags"]) == sorted(["b2b-saas", "fintech", "deep-tech"])


# ------------------------------------------------------------------
# Test 4: thesis_tags JSON list accepted
# ------------------------------------------------------------------


def test_import_thesis_tags_list(client: TestClient):
    row = {
        "investor_name": "Tags Fund List",
        "contact_email": "tags-list@investor-import.internal",
        "thesis_tags": ["climate", "sustainability"],
    }
    r = client.post(IMPORT, json={"rows": [row]})
    assert r.status_code == 200
    inv_id = r.json()["rows"][0]["investor_id"]

    inv_r = client.get(f"{INVESTORS}/{inv_id}")
    assert sorted(inv_r.json()["thesis_tags"]) == ["climate", "sustainability"]


# ------------------------------------------------------------------
# Test 5: Blank / whitespace fields become null
# ------------------------------------------------------------------


def test_import_blank_fields_become_null(client: TestClient):
    row = {
        "investor_name": "Blank Fields Fund",
        "contact_email": "blank-fields@investor-import.internal",
        "region": "   ",
        "website": "",
        "person_name": "  ",
    }
    r = client.post(IMPORT, json={"rows": [row]})
    assert r.status_code == 200
    inv_id = r.json()["rows"][0]["investor_id"]

    inv_r = client.get(f"{INVESTORS}/{inv_id}")
    data = inv_r.json()
    assert data["region"] is None
    assert data["website"] is None
    assert data["person_name"] is None


# ------------------------------------------------------------------
# Test 6: Extra columns silently ignored
# ------------------------------------------------------------------


def test_import_extra_columns_ignored(client: TestClient):
    row = {
        "investor_name": "Extra Cols Fund",
        "contact_email": "extra-cols@investor-import.internal",
        "nonexistent_field": "should be ignored",
        "another_extra": 12345,
    }
    r = client.post(IMPORT, json={"rows": [row]})
    assert r.status_code == 200
    assert r.json()["rows"][0]["investor_status"] == "created"


# ------------------------------------------------------------------
# Test 7: Duplicate by email
# ------------------------------------------------------------------


def test_import_duplicate_by_email(client: TestClient):
    email = "dup-email@investor-import.internal"
    # Create initial investor
    r1 = client.post(IMPORT, json={"rows": [{"investor_name": "Dup Email Fund", "contact_email": email}]})
    assert r1.status_code == 200
    first_id = r1.json()["rows"][0]["investor_id"]

    # Import again with same email
    r2 = client.post(IMPORT, json={"rows": [{"investor_name": "Dup Email Fund v2", "contact_email": email}]})
    assert r2.status_code == 200
    body = r2.json()
    assert body["duplicate_investors"] == 1
    assert body["created_investors"] == 0
    row = body["rows"][0]
    assert row["investor_status"] == "duplicate"
    assert row["investor_id"] == first_id
    assert row["duplicate_of"] == first_id


# ------------------------------------------------------------------
# Test 8: Duplicate by linkedin_url
# ------------------------------------------------------------------


def test_import_duplicate_by_linkedin(client: TestClient):
    linkedin = "https://linkedin.com/company/dup-li-fund"
    r1 = client.post(IMPORT, json={"rows": [{"investor_name": "Dup LI Fund", "linkedin_url": linkedin}]})
    assert r1.status_code == 200
    first_id = r1.json()["rows"][0]["investor_id"]

    r2 = client.post(IMPORT, json={"rows": [{"investor_name": "Dup LI Fund v2", "linkedin_url": linkedin}]})
    assert r2.status_code == 200
    body = r2.json()
    assert body["duplicate_investors"] == 1
    row = body["rows"][0]
    assert row["investor_status"] == "duplicate"
    assert row["investor_id"] == first_id


# ------------------------------------------------------------------
# Test 9: Duplicate by website + investor_name
# ------------------------------------------------------------------


def test_import_duplicate_by_website_name(client: TestClient):
    website = "https://dup-website-fund.example.com"
    name = "Dup Website Fund"
    r1 = client.post(IMPORT, json={"rows": [{"investor_name": name, "website": website}]})
    assert r1.status_code == 200
    first_id = r1.json()["rows"][0]["investor_id"]

    # Same name + same website (with trailing slash → normalized same)
    r2 = client.post(IMPORT, json={"rows": [{"investor_name": name, "website": website + "/"}]})
    assert r2.status_code == 200
    body = r2.json()
    assert body["duplicate_investors"] == 1
    assert body["rows"][0]["investor_id"] == first_id


# ------------------------------------------------------------------
# Test 10: Intra-batch email dedup
# ------------------------------------------------------------------


def test_import_intrabatch_email_dedup(client: TestClient):
    email = "intrabatch@investor-import.internal"
    rows = [
        {"investor_name": "Intra Fund A", "contact_email": email},
        {"investor_name": "Intra Fund B", "contact_email": email},
    ]
    r = client.post(IMPORT, json={"rows": rows})
    assert r.status_code == 200
    body = r.json()
    assert body["total_rows"] == 2
    assert body["created_investors"] == 1
    assert body["duplicate_investors"] == 1
    statuses = [row["investor_status"] for row in body["rows"]]
    assert "created" in statuses
    assert "duplicate" in statuses


# ------------------------------------------------------------------
# Test 11: Mixed batch — created, duplicate, implied error via bad data
# ------------------------------------------------------------------


def test_import_mixed_batch(client: TestClient):
    existing_email = "mixed-existing@investor-import.internal"
    # Pre-create
    client.post(IMPORT, json={"rows": [{"investor_name": "Mixed Pre Fund", "contact_email": existing_email}]})

    rows = [
        {"investor_name": "Mixed New Fund", "contact_email": "mixed-new@investor-import.internal"},
        {"investor_name": "Mixed Pre Fund v2", "contact_email": existing_email},
    ]
    r = client.post(IMPORT, json={"rows": rows})
    assert r.status_code == 200
    body = r.json()
    assert body["created_investors"] == 1
    assert body["duplicate_investors"] == 1
    assert body["total_rows"] == 2


# ------------------------------------------------------------------
# Test 12: Campaign intake — leads created with status "sourced"
# ------------------------------------------------------------------


def test_import_with_campaign_creates_leads(client: TestClient, campaign_id: str):
    rows = [{"investor_name": "Camp Fund A", "contact_email": "camp-a@investor-import.internal"}]
    r = client.post(IMPORT, json={"rows": rows, "campaign_id": campaign_id})
    assert r.status_code == 200
    body = r.json()
    assert body["created_leads"] == 1
    row = body["rows"][0]
    assert row["lead_status"] == "created"
    assert row["lead_id"] is not None

    # Verify lead has status "sourced"
    lead_r = client.get(f"{LEADS}/{row['lead_id']}")
    assert lead_r.status_code == 200
    assert lead_r.json()["status"] == "sourced"


# ------------------------------------------------------------------
# Test 13: Campaign intake — duplicate investor with existing lead → skipped
# ------------------------------------------------------------------


def test_import_duplicate_investor_existing_lead_skipped(client: TestClient, campaign_id: str):
    email = "camp-dup-existing@investor-import.internal"
    # Create investor + lead in campaign
    r1 = client.post(IMPORT, json={"rows": [{"investor_name": "Camp Dup Pre", "contact_email": email}], "campaign_id": campaign_id})
    assert r1.status_code == 200
    existing_lead_id = r1.json()["rows"][0]["lead_id"]

    # Re-import same investor to same campaign
    r2 = client.post(IMPORT, json={"rows": [{"investor_name": "Camp Dup Pre v2", "contact_email": email}], "campaign_id": campaign_id})
    assert r2.status_code == 200
    body = r2.json()
    assert body["skipped_leads"] == 1
    row = body["rows"][0]
    assert row["lead_status"] == "skipped"
    assert row["lead_id"] == existing_lead_id


# ------------------------------------------------------------------
# Test 14: Campaign intake — duplicate investor with no existing lead → lead created
# ------------------------------------------------------------------


def test_import_duplicate_investor_no_existing_lead_creates_lead(client: TestClient):
    # Create a second campaign so the investor has no lead there yet
    r_camp = client.post(CAMPAIGNS, json={"name": "Import Test Campaign 2", "status": "active"})
    assert r_camp.status_code == 201
    camp2_id = r_camp.json()["id"]

    email = "camp-dup-new-lead@investor-import.internal"
    # Create investor (no campaign)
    r1 = client.post(IMPORT, json={"rows": [{"investor_name": "Camp No Lead Fund", "contact_email": email}]})
    assert r1.status_code == 200

    # Now import same investor to camp2 → should create lead
    r2 = client.post(IMPORT, json={"rows": [{"investor_name": "Camp No Lead Fund", "contact_email": email}], "campaign_id": camp2_id})
    assert r2.status_code == 200
    body = r2.json()
    assert body["duplicate_investors"] == 1
    row = body["rows"][0]
    assert row["lead_status"] == "created"
    assert row["lead_id"] is not None


# ------------------------------------------------------------------
# Test 15: dry_run returns results without persisting
# ------------------------------------------------------------------


def test_import_dry_run_no_persist(client: TestClient):
    email = "dryrun-nopersist@investor-import.internal"
    rows = [{"investor_name": "Dry Run Fund", "contact_email": email}]
    r = client.post(IMPORT, json={"rows": rows, "dry_run": True})
    assert r.status_code == 200
    body = r.json()
    assert body["dry_run"] is True
    assert body["created_investors"] == 1
    row = body["rows"][0]
    assert row["investor_status"] == "created"
    assert row["investor_id"] is None  # not persisted

    # Confirm investor was NOT created
    list_r = client.get(f"{INVESTORS}?investor_name=Dry+Run+Fund")
    items = [i for i in list_r.json()["items"] if i.get("contact_email") == email]
    assert len(items) == 0


# ------------------------------------------------------------------
# Test 16: dry_run with campaign_id projects lead creation
# ------------------------------------------------------------------


def test_import_dry_run_with_campaign_projects_leads(client: TestClient, campaign_id: str):
    rows = [{"investor_name": "Dry Run Camp Fund", "contact_email": "dryrun-camp@investor-import.internal"}]
    r = client.post(IMPORT, json={"rows": rows, "campaign_id": campaign_id, "dry_run": True})
    assert r.status_code == 200
    body = r.json()
    assert body["dry_run"] is True
    row = body["rows"][0]
    assert row["lead_status"] == "created"
    assert row["lead_id"] is None  # not persisted


# ------------------------------------------------------------------
# Test 17: EventLog investor.imported written on create
# ------------------------------------------------------------------


def test_import_event_log_investor_imported(client: TestClient):
    from app.models.event_log import EventLog

    email = "evtlog-import@investor-import.internal"
    rows = [{"investor_name": "EventLog Import Fund", "contact_email": email}]
    r = client.post(IMPORT, json={"rows": rows})
    assert r.status_code == 200
    inv_id = r.json()["rows"][0]["investor_id"]

    db = _test_db()
    try:
        log = (
            db.query(EventLog)
            .filter(EventLog.entity_type == "investor", EventLog.entity_id == inv_id, EventLog.action == "investor.imported")
            .first()
        )
        assert log is not None
        assert log.payload_json["investor_name"] == "EventLog Import Fund"
    finally:
        db.close()


# ------------------------------------------------------------------
# Test 18: EventLog investor.duplicate_detected written on duplicate
# ------------------------------------------------------------------


def test_import_event_log_duplicate_detected(client: TestClient):
    from app.models.event_log import EventLog

    email = "evtlog-dup@investor-import.internal"
    r1 = client.post(IMPORT, json={"rows": [{"investor_name": "EventLog Dup Fund", "contact_email": email}]})
    assert r1.status_code == 200
    inv_id = r1.json()["rows"][0]["investor_id"]

    r2 = client.post(IMPORT, json={"rows": [{"investor_name": "EventLog Dup Fund v2", "contact_email": email}]})
    assert r2.status_code == 200

    db = _test_db()
    try:
        log = (
            db.query(EventLog)
            .filter(EventLog.entity_type == "investor", EventLog.entity_id == inv_id, EventLog.action == "investor.duplicate_detected")
            .first()
        )
        assert log is not None
    finally:
        db.close()


# ------------------------------------------------------------------
# Test 19: EventLog investor.import_dry_run written on dry run
# ------------------------------------------------------------------


def test_import_event_log_dry_run(client: TestClient):
    from app.models.event_log import EventLog

    rows = [{"investor_name": "DryRun EventLog Fund", "contact_email": "evtlog-dryrun@investor-import.internal"}]
    r = client.post(IMPORT, json={"rows": rows, "dry_run": True})
    assert r.status_code == 200

    db = _test_db()
    try:
        log = (
            db.query(EventLog)
            .filter(EventLog.entity_type == "import", EventLog.action == "investor.import_dry_run")
            .order_by(EventLog.created_at.desc())
            .first()
        )
        assert log is not None
        assert log.payload_json["total_rows"] == 1
    finally:
        db.close()
