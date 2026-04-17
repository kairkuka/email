"""
Manual curated discovery provider.

A hand-curated fixture dataset of investors, keyed by region/thesis.
Different from the mock provider — distinct fund names, regions, and theses
so tests can assert that provider routing actually selects the right adapter.
"""
from __future__ import annotations

from app.services.discovery_providers.base import CandidateRow

_MANUAL_CANDIDATES: list[CandidateRow] = [
    CandidateRow(
        investor_name="Silk Road Ventures",
        person_name="Nassim Rahimi",
        role="General Partner",
        website="https://silkroadventures.co",
        linkedin_url="https://linkedin.com/company/silk-road-ventures",
        country="Uzbekistan",
        region="Central Asia",
        stage_focus="Seed",
        thesis_tags=["fintech", "agriculture-tech"],
        contact_email="nassim@silkroadventures.co",
        contact_confidence="medium",
        source="manual_curated",
        external_id="mc-001",
        raw_payload={"source": "manual_curated", "id": "mc-001"},
    ),
    CandidateRow(
        investor_name="Bosphorus Capital",
        person_name="Elif Kaya",
        role="Investment Director",
        website="https://bosphoruscapital.com",
        linkedin_url="https://linkedin.com/company/bosphorus-capital",
        country="Turkey",
        region="MENA",
        stage_focus="Series A",
        thesis_tags=["e-commerce", "logistics"],
        contact_email="elif@bosphoruscapital.com",
        contact_confidence="high",
        source="manual_curated",
        external_id="mc-002",
        raw_payload={"source": "manual_curated", "id": "mc-002"},
    ),
    CandidateRow(
        investor_name="Nordic Tech Seed",
        person_name="Erik Lindqvist",
        role="Partner",
        website="https://nordictechseed.se",
        linkedin_url="https://linkedin.com/company/nordic-tech-seed",
        country="Sweden",
        region="Europe",
        stage_focus="Seed",
        thesis_tags=["cleantech", "enterprise-saas"],
        contact_email="erik@nordictechseed.se",
        contact_confidence="high",
        source="manual_curated",
        external_id="mc-003",
        raw_payload={"source": "manual_curated", "id": "mc-003"},
    ),
    CandidateRow(
        investor_name="Bay Area Angels",
        person_name="Marcus Webb",
        role="Lead Investor",
        website="https://bayareaangels.com",
        linkedin_url="https://linkedin.com/company/bay-area-angels",
        country="USA",
        region="US",
        stage_focus="Pre-Seed",
        thesis_tags=["b2b-saas", "developer-tools"],
        contact_email="marcus@bayareaangels.com",
        contact_confidence="medium",
        source="manual_curated",
        external_id="mc-004",
        raw_payload={"source": "manual_curated", "id": "mc-004"},
    ),
    CandidateRow(
        investor_name="Indochina Ventures",
        person_name="Minh Nguyen",
        role="Managing Partner",
        website="https://indochinaventures.vn",
        linkedin_url="https://linkedin.com/company/indochina-ventures",
        country="Vietnam",
        region="Southeast Asia",
        stage_focus="Series A",
        thesis_tags=["fintech", "healthtech"],
        contact_email="minh@indochinaventures.vn",
        contact_confidence="high",
        source="manual_curated",
        external_id="mc-005",
        raw_payload={"source": "manual_curated", "id": "mc-005"},
    ),
]


class ManualCuratedProvider:
    """Deterministic hand-curated fixture provider. No external calls."""

    def search(
        self,
        region: str | None,
        country: str | None,
        thesis: str | None,
        stage: str | None,
    ) -> list[CandidateRow]:
        results = list(_MANUAL_CANDIDATES)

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
