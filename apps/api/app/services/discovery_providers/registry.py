"""
Provider registry — single place that maps source_type → provider instance.

Adding a new real provider (Crunchbase, Apollo, LinkedIn, etc.) requires only:
  1. Implement DiscoveryProvider protocol in a new file.
  2. Add an entry to _PROVIDERS and _SOURCE_META below.
  3. Nothing in route handlers or service code changes.
"""
from __future__ import annotations

from app.services.discovery_providers.base import CandidateRow, DiscoveryProvider
from app.services.discovery_providers.manual_curated_provider import ManualCuratedProvider
from app.services.discovery_providers.mock_provider import MockDiscoveryProvider
from app.services.discovery_providers.seed_list_provider import SeedListProvider

# Ordered list preserves display order on the frontend.
_SOURCE_META: list[dict] = [
    {
        "source_type": "mock",
        "display_name": "Mock Provider",
        "description": (
            "Deterministic mock candidates covering all supported regions. "
            "Used for development and automated tests."
        ),
        "active": True,
    },
    {
        "source_type": "manual_curated",
        "display_name": "Manual Curated",
        "description": (
            "Hand-curated internal fixture dataset organized by region and thesis. "
            "Suitable for demo and QA environments."
        ),
        "active": True,
    },
    {
        "source_type": "seed_list",
        "display_name": "Seed List",
        "description": (
            "Static seed pool of investors for initial outreach campaigns. "
            "Sourced from public conference attendee lists and press coverage."
        ),
        "active": True,
    },
]

SUPPORTED_SOURCE_TYPES: frozenset[str] = frozenset(m["source_type"] for m in _SOURCE_META)


class ProviderRegistry:
    """Maps source_type strings to DiscoveryProvider instances."""

    def __init__(self) -> None:
        self._providers: dict[str, DiscoveryProvider] = {
            "mock": MockDiscoveryProvider(),
            "manual_curated": ManualCuratedProvider(),
            "seed_list": SeedListProvider(),
        }

    def get(self, source_type: str) -> DiscoveryProvider:
        """Return provider for source_type. Raises ValueError for unknown types."""
        provider = self._providers.get(source_type)
        if provider is None:
            supported = ", ".join(sorted(self._providers))
            raise ValueError(
                f"Unsupported source_type '{source_type}'. Supported: {supported}"
            )
        return provider

    def supported_source_types(self) -> frozenset[str]:
        return frozenset(self._providers)

    def source_info(self) -> list[dict]:
        return [m for m in _SOURCE_META if m["source_type"] in self._providers]
