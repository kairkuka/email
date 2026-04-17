"""
Deterministic mock discovery provider.

Returns a fixed set of candidates, optionally filtered by region/country/stage/thesis.
Used in tests and as the default V1 provider.  The data never changes between runs,
so tests can assert on exact investor names without flakiness.
"""
from __future__ import annotations

from app.services.discovery_providers.base import CandidateRow

_MOCK_CANDIDATES: list[CandidateRow] = [
    CandidateRow(
        investor_name="Acme Ventures",
        person_name="John Smith",
        role="Partner",
        website="https://acme.vc",
        linkedin_url="https://linkedin.com/company/acme-ventures",
        country="USA",
        region="US",
        stage_focus="Series A",
        thesis_tags=["b2b-saas", "fintech"],
        contact_email="john@acme.vc",
        contact_confidence="high",
        source="mock",
        external_id="mock-001",
        raw_payload={"mock": True, "id": "mock-001"},
    ),
    CandidateRow(
        investor_name="Horizon Capital",
        person_name="Sarah Chen",
        role="Managing Director",
        website="https://horizon.capital",
        linkedin_url="https://linkedin.com/company/horizon-capital",
        country="Singapore",
        region="Southeast Asia",
        stage_focus="Series B",
        thesis_tags=["deep-tech", "climate"],
        contact_email="sarah@horizon.capital",
        contact_confidence="medium",
        source="mock",
        external_id="mock-002",
        raw_payload={"mock": True, "id": "mock-002"},
    ),
    CandidateRow(
        investor_name="MENA Growth Fund",
        person_name="Ahmad Al-Hassan",
        role="Investment Director",
        website="https://menagrowth.fund",
        linkedin_url="https://linkedin.com/company/mena-growth-fund",
        country="UAE",
        region="MENA",
        stage_focus="Seed",
        thesis_tags=["fintech", "e-commerce"],
        contact_email="ahmad@menagrowth.fund",
        contact_confidence="high",
        source="mock",
        external_id="mock-003",
        raw_payload={"mock": True, "id": "mock-003"},
    ),
    CandidateRow(
        investor_name="Central Asia Invest",
        person_name="Aibek Dzhaksybekov",
        role="General Partner",
        website="https://centralasiainvest.kz",
        linkedin_url="https://linkedin.com/company/central-asia-invest",
        country="Kazakhstan",
        region="Central Asia",
        stage_focus="Seed",
        thesis_tags=["fintech", "logistics"],
        contact_email="aibek@cai.kz",
        contact_confidence="medium",
        source="mock",
        external_id="mock-004",
        raw_payload={"mock": True, "id": "mock-004"},
    ),
    CandidateRow(
        investor_name="Euro Tech Partners",
        person_name="Lena Müller",
        role="Investment Manager",
        website="https://eurotechpartners.eu",
        linkedin_url="https://linkedin.com/company/euro-tech-partners",
        country="Germany",
        region="Europe",
        stage_focus="Series A",
        thesis_tags=["enterprise-saas", "climate"],
        contact_email="lena@eurotechpartners.eu",
        contact_confidence="high",
        source="mock",
        external_id="mock-005",
        raw_payload={"mock": True, "id": "mock-005"},
    ),
]


class MockDiscoveryProvider:
    """Deterministic mock — safe to use in tests without any network calls."""

    def search(
        self,
        region: str | None,
        country: str | None,
        thesis: str | None,
        stage: str | None,
    ) -> list[CandidateRow]:
        results = list(_MOCK_CANDIDATES)

        if region is not None:
            results = [
                r for r in results
                if r.region and r.region.lower() == region.lower()
            ]
        if country is not None:
            results = [
                r for r in results
                if r.country and r.country.lower() == country.lower()
            ]
        if stage is not None:
            results = [
                r for r in results
                if r.stage_focus and stage.lower() in r.stage_focus.lower()
            ]
        if thesis is not None:
            results = [
                r for r in results
                if r.thesis_tags and any(thesis.lower() in t.lower() for t in r.thesis_tags)
            ]

        return results
