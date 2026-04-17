"""
Abstract interface for discovery data providers.

V1 ships with only a deterministic mock provider.  Future implementations
(Crunchbase, LinkedIn, Apollo, etc.) implement DiscoveryProvider without
changing any service or endpoint code.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable


@dataclass
class CandidateRow:
    investor_name: str
    person_name: str | None = None
    role: str | None = None
    website: str | None = None
    linkedin_url: str | None = None
    country: str | None = None
    region: str | None = None
    stage_focus: str | None = None
    thesis_tags: list[str] | None = field(default=None)
    contact_email: str | None = None
    contact_confidence: str | None = None
    source: str | None = None
    source_url: str | None = None
    notes: str | None = None
    external_id: str | None = None
    raw_payload: dict | None = field(default=None)


@runtime_checkable
class DiscoveryProvider(Protocol):
    def search(
        self,
        region: str | None,
        country: str | None,
        thesis: str | None,
        stage: str | None,
    ) -> list[CandidateRow]: ...
