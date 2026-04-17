from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.discovery_result import DiscoveryResult
from app.models.discovery_search import DiscoverySearch
from app.models.event_log import EventLog
from app.schemas.discovery import (
    DiscoveryPromoteResponse,
    DiscoveryRunResponse,
    DiscoverySearchCreate,
)
from app.schemas.intake import InvestorImportRequest, InvestorImportRow
from app.services.discovery_providers.registry import ProviderRegistry
from app.services.investor_intake_service import InvestorIntakeService


class DiscoveryService:
    def __init__(self, db: Session, registry: ProviderRegistry) -> None:
        self._db = db
        self._registry = registry

    # ------------------------------------------------------------------
    # Search lifecycle
    # ------------------------------------------------------------------

    def create_search(self, body: DiscoverySearchCreate) -> DiscoverySearch:
        if body.source_type not in self._registry.supported_source_types():
            self._db.add(EventLog(
                entity_type="discovery_search",
                entity_id="rejected",
                action="discovery.unsupported_source_rejected",
                payload_json={
                    "source_type": body.source_type,
                    "query_name": body.query_name,
                },
            ))
            self._db.commit()
            supported = ", ".join(sorted(self._registry.supported_source_types()))
            raise ValueError(
                f"Unsupported source_type '{body.source_type}'. Supported: {supported}"
            )

        search = DiscoverySearch(
            query_name=body.query_name,
            campaign_id=body.campaign_id,
            region=body.region,
            country=body.country,
            thesis=body.thesis,
            stage=body.stage,
            source_type=body.source_type,
            status="pending",
            result_count=0,
        )
        self._db.add(search)
        self._db.flush()
        self._db.add(EventLog(
            entity_type="discovery_search",
            entity_id=search.id,
            action="discovery.search_created",
            payload_json={"query_name": body.query_name, "source_type": body.source_type},
        ))
        self._db.commit()
        self._db.refresh(search)
        return search

    def run_search(self, search_id: str) -> DiscoveryRunResponse:
        search = self._db.get(DiscoverySearch, search_id)
        if search is None:
            raise ValueError(f"DiscoverySearch '{search_id}' not found")

        search.status = "running"
        self._db.flush()

        # Route to the correct provider based on stored source_type
        provider = self._registry.get(search.source_type)
        self._db.add(EventLog(
            entity_type="discovery_search",
            entity_id=search_id,
            action="discovery.provider_selected",
            payload_json={"source_type": search.source_type},
        ))

        candidates = provider.search(
            region=search.region,
            country=search.country,
            thesis=search.thesis,
            stage=search.stage,
        )

        # Build dedup sets from results already stored for this search
        existing_external_ids: set[str] = set()
        existing_name_sources: set[str] = set()
        for row in (
            self._db.query(DiscoveryResult)
            .filter(DiscoveryResult.search_id == search_id)
            .all()
        ):
            if row.external_id:
                existing_external_ids.add(row.external_id)
            existing_name_sources.add(
                f"{(row.investor_name or '').lower()}|{(row.source or '')}"
            )

        new_count = 0
        dup_count = 0

        for candidate in candidates:
            # Dedup by external_id first, then investor_name+source
            if candidate.external_id and candidate.external_id in existing_external_ids:
                dup_count += 1
                continue
            ns_key = f"{candidate.investor_name.lower()}|{candidate.source or ''}"
            if ns_key in existing_name_sources:
                dup_count += 1
                continue

            result = DiscoveryResult(
                search_id=search_id,
                external_id=candidate.external_id,
                investor_name=candidate.investor_name,
                person_name=candidate.person_name,
                role=candidate.role,
                website=candidate.website,
                linkedin_url=candidate.linkedin_url,
                country=candidate.country,
                region=candidate.region,
                stage_focus=candidate.stage_focus,
                thesis_tags=candidate.thesis_tags,
                contact_email=candidate.contact_email,
                contact_confidence=candidate.contact_confidence,
                source=candidate.source,
                source_url=candidate.source_url,
                notes=candidate.notes,
                raw_payload_json=candidate.raw_payload,
                review_status="new",
            )
            self._db.add(result)

            if candidate.external_id:
                existing_external_ids.add(candidate.external_id)
            existing_name_sources.add(ns_key)
            new_count += 1

        search.status = "completed"
        search.result_count = (search.result_count or 0) + new_count

        self._db.add(EventLog(
            entity_type="discovery_search",
            entity_id=search_id,
            action="discovery.search_run",
            payload_json={
                "new_results": new_count,
                "duplicate_results": dup_count,
                "total_results": search.result_count,
                "source_type": search.source_type,
            },
        ))
        self._db.commit()

        return DiscoveryRunResponse(
            search_id=search_id,
            status="completed",
            new_results=new_count,
            duplicate_results=dup_count,
            total_results=search.result_count,
        )

    # ------------------------------------------------------------------
    # Promote single result to CRM
    # ------------------------------------------------------------------

    def promote_result(self, result_id: str) -> DiscoveryPromoteResponse:
        result = self._db.get(DiscoveryResult, result_id)
        if result is None:
            raise ValueError(f"DiscoveryResult '{result_id}' not found")

        search = self._db.get(DiscoverySearch, result.search_id)
        campaign_id = search.campaign_id if search else None

        row = InvestorImportRow(
            investor_name=result.investor_name,
            person_name=result.person_name,
            role=result.role,
            website=result.website,
            linkedin_url=result.linkedin_url,
            country=result.country,
            region=result.region,
            stage_focus=result.stage_focus,
            thesis_tags=result.thesis_tags,
            contact_email=result.contact_email,
            contact_confidence=result.contact_confidence,
            source=result.source,
            notes=result.notes,
        )
        request = InvestorImportRequest(rows=[row], campaign_id=campaign_id, dry_run=False)

        svc = InvestorIntakeService(db=self._db)
        summary = svc.process_import(request)
        row_result = summary.rows[0]

        result.review_status = "promoted"
        self._db.add(EventLog(
            entity_type="discovery_result",
            entity_id=result_id,
            action="discovery.result_promoted",
            payload_json={
                "investor_status": row_result.investor_status,
                "investor_id": row_result.investor_id,
                "campaign_id": campaign_id,
            },
        ))
        self._db.commit()

        return DiscoveryPromoteResponse(
            result_id=result_id,
            investor_status=row_result.investor_status,
            investor_id=row_result.investor_id,
            lead_status=row_result.lead_status,
            lead_id=row_result.lead_id,
            campaign_id=campaign_id,
        )

    # ------------------------------------------------------------------
    # Review
    # ------------------------------------------------------------------

    def update_result_review(
        self, result_id: str, review_status: str | None, notes: str | None
    ) -> DiscoveryResult:
        result = self._db.get(DiscoveryResult, result_id)
        if result is None:
            raise ValueError(f"DiscoveryResult '{result_id}' not found")

        if review_status is not None:
            result.review_status = review_status
        if notes is not None:
            result.notes = notes

        self._db.add(EventLog(
            entity_type="discovery_result",
            entity_id=result_id,
            action="discovery.result_reviewed",
            payload_json={"review_status": result.review_status},
        ))
        self._db.commit()
        self._db.refresh(result)
        return result
