"""
DB smoke tests — run against an in-memory SQLite instance.
These verify that all models can be imported, tables created,
and basic FK relationships work correctly.
"""
import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import Session, sessionmaker

import app.models  # noqa: F401 — ensures all models register with Base
from app.db.base import Base
from app.models import Campaign, Draft, EventLog, Investor, Lead, Message


@pytest.fixture(scope="module")
def db() -> Session:  # type: ignore[return]
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(bind=engine)
    session = TestSession()
    yield session
    session.close()
    Base.metadata.drop_all(engine)


# ---------------------------------------------------------------------------
# Table creation
# ---------------------------------------------------------------------------


def test_all_tables_created(db: Session) -> None:
    tables = inspect(db.bind).get_table_names()  # type: ignore[arg-type]
    expected = {"campaigns", "investors", "leads", "drafts", "messages", "event_logs"}
    assert expected.issubset(set(tables)), f"Missing tables: {expected - set(tables)}"


# ---------------------------------------------------------------------------
# Insert individual entities
# ---------------------------------------------------------------------------


def test_create_campaign(db: Session) -> None:
    c = Campaign(name="Seed Round EU", region="Europe", status="active", send_cap_daily=5)
    db.add(c)
    db.commit()
    db.refresh(c)
    assert c.id is not None
    assert c.created_at is not None
    assert c.updated_at is not None


def test_create_investor(db: Session) -> None:
    inv = Investor(
        investor_name="Acme Ventures",
        person_name="Jane Doe",
        contact_email="jane@acme.vc",
        thesis_tags=["b2b-saas", "fintech"],
        contact_confidence="high",
    )
    db.add(inv)
    db.commit()
    db.refresh(inv)
    assert inv.id is not None
    assert inv.thesis_tags == ["b2b-saas", "fintech"]


def test_create_lead_linked_to_campaign_and_investor(db: Session) -> None:
    campaign = db.query(Campaign).first()
    investor = db.query(Investor).first()
    assert campaign is not None
    assert investor is not None

    lead = Lead(
        campaign_id=campaign.id,
        investor_id=investor.id,
        fit_score=0.85,
        fit_reason="Strong thesis alignment",
        status="new",
    )
    db.add(lead)
    db.commit()
    db.refresh(lead)
    assert lead.id is not None
    assert lead.campaign_id == campaign.id
    assert lead.investor_id == investor.id


# ---------------------------------------------------------------------------
# Insert child entities and check relationships
# ---------------------------------------------------------------------------


def test_create_draft_linked_to_lead(db: Session) -> None:
    lead = db.query(Lead).first()
    assert lead is not None

    draft = Draft(
        lead_id=lead.id,
        subject="Quick intro",
        body="Hi Jane, ...",
        approval_status="pending",
    )
    db.add(draft)
    db.commit()
    db.refresh(draft)
    assert draft.id is not None
    assert draft.lead_id == lead.id


def test_create_message_linked_to_lead(db: Session) -> None:
    lead = db.query(Lead).first()
    assert lead is not None

    msg = Message(
        lead_id=lead.id,
        provider="outlook",
        direction="outbound",
        subject="Quick intro",
        body_snapshot="Hi Jane, ...",
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)
    assert msg.id is not None
    assert msg.provider == "outlook"


def test_create_event_log(db: Session) -> None:
    lead = db.query(Lead).first()
    assert lead is not None

    event = EventLog(
        entity_type="lead",
        entity_id=lead.id,
        action="status_changed",
        payload_json={"from": "new", "to": "contacted"},
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    assert event.id is not None
    assert isinstance(event.payload_json, dict)
    assert event.payload_json.get("from") == "new"


# ---------------------------------------------------------------------------
# Relationships
# ---------------------------------------------------------------------------


def test_lead_relationships(db: Session) -> None:
    lead = db.query(Lead).first()
    assert lead is not None

    assert lead.campaign is not None
    assert lead.investor is not None
    assert len(lead.drafts) >= 1
    assert len(lead.messages) >= 1


def test_campaign_has_leads(db: Session) -> None:
    campaign = db.query(Campaign).first()
    assert campaign is not None
    assert len(campaign.leads) >= 1


def test_investor_has_leads(db: Session) -> None:
    investor = db.query(Investor).first()
    assert investor is not None
    assert len(investor.leads) >= 1
