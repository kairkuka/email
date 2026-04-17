"""
Seed list discovery provider.

A static pool of investors sourced from public conference attendee lists,
press coverage, and startup ecosystem directories.  Distinct data from both
the mock and manual-curated providers so routing tests are unambiguous.
"""
from __future__ import annotations

from app.services.discovery_providers.base import CandidateRow

_SEED_CANDIDATES: list[CandidateRow] = [
    CandidateRow(
        investor_name="Gulf Innovation Fund",
        person_name="Khalid Al-Rashidi",
        role="Chief Investment Officer",
        website="https://gulfinnovation.fund",
        linkedin_url="https://linkedin.com/company/gulf-innovation-fund",
        country="Saudi Arabia",
        region="MENA",
        stage_focus="Series A",
        thesis_tags=["smart-cities", "fintech"],
        contact_email="khalid@gulfinnovation.fund",
        contact_confidence="high",
        source="seed_list",
        external_id="sl-001",
        raw_payload={"source": "seed_list", "id": "sl-001"},
    ),
    CandidateRow(
        investor_name="Steppe Capital Partners",
        person_name="Yerzhan Abenov",
        role="Founding Partner",
        website="https://steppecapital.kz",
        linkedin_url="https://linkedin.com/company/steppe-capital-partners",
        country="Kazakhstan",
        region="Central Asia",
        stage_focus="Pre-Seed",
        thesis_tags=["logistics", "supply-chain"],
        contact_email="yerzhan@steppecapital.kz",
        contact_confidence="medium",
        source="seed_list",
        external_id="sl-002",
        raw_payload={"source": "seed_list", "id": "sl-002"},
    ),
    CandidateRow(
        investor_name="Mekong Delta Fund",
        person_name="Sophal Chhun",
        role="Investment Manager",
        website="https://mekongdeltafund.io",
        linkedin_url="https://linkedin.com/company/mekong-delta-fund",
        country="Cambodia",
        region="Southeast Asia",
        stage_focus="Seed",
        thesis_tags=["agritech", "climate"],
        contact_email="sophal@mekongdeltafund.io",
        contact_confidence="medium",
        source="seed_list",
        external_id="sl-003",
        raw_payload={"source": "seed_list", "id": "sl-003"},
    ),
    CandidateRow(
        investor_name="Hanseatic Ventures",
        person_name="Tobias Brandt",
        role="Partner",
        website="https://hanseaticventures.de",
        linkedin_url="https://linkedin.com/company/hanseatic-ventures",
        country="Germany",
        region="Europe",
        stage_focus="Series B",
        thesis_tags=["deep-tech", "industrial-iot"],
        contact_email="tobias@hanseaticventures.de",
        contact_confidence="high",
        source="seed_list",
        external_id="sl-004",
        raw_payload={"source": "seed_list", "id": "sl-004"},
    ),
    CandidateRow(
        investor_name="Pacific Rim Accelerator",
        person_name="Diana Park",
        role="Managing Director",
        website="https://pacificrimaccelerator.com",
        linkedin_url="https://linkedin.com/company/pacific-rim-accelerator",
        country="USA",
        region="US",
        stage_focus="Pre-Seed",
        thesis_tags=["consumer-tech", "marketplace"],
        contact_email="diana@pacificrimaccelerator.com",
        contact_confidence="medium",
        source="seed_list",
        external_id="sl-005",
        raw_payload={"source": "seed_list", "id": "sl-005"},
    ),
]


class SeedListProvider:
    """Deterministic static seed pool. No external calls."""

    def search(
        self,
        region: str | None,
        country: str | None,
        thesis: str | None,
        stage: str | None,
    ) -> list[CandidateRow]:
        results = list(_SEED_CANDIDATES)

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
