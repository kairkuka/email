"""
LeadScoringService — enriches lead fit_reason with region-aware scoring context.

V1 design:
- fit_score is preserved as-is (user-provided); only fit_reason is enriched.
- Enrichment is idempotent: re-scoring a lead that already has region context
  appended will not double-append (handled inside RegionScoringHelper).
- All scoring is deterministic (no LLM calls).
"""
import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session, selectinload

from app.models.event_log import EventLog
from app.models.lead import Lead
from app.services.region_scoring import RegionScoringHelper


@dataclass
class ScoreBatchResult:
    requested_count: int
    updated_count: int
    skipped_count: int


class LeadScoringService:
    def __init__(self, db: Session, scoring_helper: RegionScoringHelper) -> None:
        self._db = db
        self._helper = scoring_helper

    def score_lead(self, lead_id: str) -> Lead:
        """Enrich fit_reason for one lead. Raises ValueError if lead not found."""
        lead = self._load(lead_id)
        if lead is None:
            raise ValueError(f"Lead {lead_id!r} not found")

        region_key = lead.campaign.region if lead.campaign else None
        lead.fit_reason = self._helper.enrich_fit_reason(lead.fit_reason, region_key)

        self._db.add(
            EventLog(
                entity_type="lead",
                entity_id=lead.id,
                action="lead.scored",
                payload_json={"region_key": region_key},
            )
        )
        self._db.commit()
        return self._load(lead_id)  # type: ignore[return-value]

    def score_batch(self, lead_ids: list[str]) -> ScoreBatchResult:
        """Enrich fit_reason for each lead in the list. Missing IDs are skipped."""
        updated = 0
        skipped = 0

        for lid in lead_ids:
            lead = self._load(lid)
            if lead is None:
                skipped += 1
                continue
            region_key = lead.campaign.region if lead.campaign else None
            lead.fit_reason = self._helper.enrich_fit_reason(lead.fit_reason, region_key)
            updated += 1

        self._db.add(
            EventLog(
                entity_type="lead",
                entity_id=str(uuid.uuid4()),
                action="lead.batch_scored",
                payload_json={
                    "requested": len(lead_ids),
                    "updated": updated,
                    "skipped": skipped,
                },
            )
        )
        self._db.commit()

        return ScoreBatchResult(
            requested_count=len(lead_ids),
            updated_count=updated,
            skipped_count=skipped,
        )

    def _load(self, lead_id: str) -> Lead | None:
        return (
            self._db.query(Lead)
            .options(selectinload(Lead.campaign), selectinload(Lead.investor))
            .filter(Lead.id == lead_id)
            .first()
        )
