"""
RegionScoringHelper — returns region-specific scoring guidance.

Used to enrich fit_reason text with region-aware signals without
redesigning the scoring pipeline.
"""
from dataclasses import dataclass, field


@dataclass
class ScoringContext:
    region_key: str
    notes: str
    key_signals: list[str] = field(default_factory=list)


_REGION_SCORING: dict[str, ScoringContext] = {
    "MENA": ScoringContext(
        region_key="MENA",
        notes=(
            "In the MENA region, weight institutional trust, relationship signals, "
            "and regional relevance more heavily than short-term metrics."
        ),
        key_signals=[
            "institutional trust",
            "regional relevance",
            "relationship signals",
            "government alignment",
        ],
    ),
    "Southeast Asia": ScoringContext(
        region_key="Southeast Asia",
        notes=(
            "In Southeast Asia, weight practical traction, market expansion potential, "
            "and regional product fit."
        ),
        key_signals=[
            "traction data",
            "Southeast Asia expansion",
            "regional fit",
            "scalability",
        ],
    ),
    "Central Asia": ScoringContext(
        region_key="Central Asia",
        notes=(
            "In Central Asia, weight regional market understanding, local partnerships, "
            "and cross-border potential."
        ),
        key_signals=[
            "regional knowledge",
            "local partnerships",
            "cross-border potential",
            "market proximity",
        ],
    ),
    "Europe": ScoringContext(
        region_key="Europe",
        notes=(
            "In Europe, weight regulatory compliance, enterprise readiness, "
            "and clear unit economics."
        ),
        key_signals=[
            "GDPR compliance",
            "enterprise readiness",
            "unit economics",
            "regulatory posture",
        ],
    ),
    "US": ScoringContext(
        region_key="US",
        notes=(
            "In the US market, weight market size, competitive differentiation, "
            "and growth velocity."
        ),
        key_signals=[
            "market size",
            "competitive differentiation",
            "growth velocity",
            "execution speed",
        ],
    ),
}


class RegionScoringHelper:
    def get_scoring_context(self, region_key: str | None) -> ScoringContext | None:
        if not region_key:
            return None
        return _REGION_SCORING.get(region_key)

    def enrich_fit_reason(
        self, base_reason: str | None, region_key: str | None
    ) -> str:
        ctx = self.get_scoring_context(region_key)
        if ctx is None:
            return base_reason or ""
        region_note = f"Region context ({ctx.region_key}): {ctx.notes}"
        # Idempotency guard: don't append if already present.
        if base_reason and region_note in base_reason:
            return base_reason
        if base_reason:
            return f"{base_reason}\n\n{region_note}"
        return region_note
