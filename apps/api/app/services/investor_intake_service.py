from __future__ import annotations

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.event_log import EventLog
from app.models.investor import Investor
from app.models.lead import Lead
from app.schemas.intake import (
    InvestorImportRequest,
    InvestorImportRow,
    InvestorImportSummary,
    RowImportResult,
)

_REGION_CANONICAL: dict[str, str] = {
    "mena": "MENA",
    "southeast asia": "Southeast Asia",
    "sea": "Southeast Asia",
    "central asia": "Central Asia",
    "europe": "Europe",
    "eu": "Europe",
    "us": "US",
    "usa": "US",
    "united states": "US",
    "united states of america": "US",
}


def _blank_to_none(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped if stripped else None


def _normalize_thesis_tags(raw: str | list[str] | None) -> list[str] | None:
    if raw is None:
        return None
    if isinstance(raw, list):
        tags = [t.strip() for t in raw if t and t.strip()]
        return tags if tags else None
    # comma-separated string
    tags = [t.strip() for t in raw.split(",") if t.strip()]
    return tags if tags else None


def _normalize_region(raw: str | None) -> str | None:
    if raw is None:
        return None
    stripped = raw.strip()
    if not stripped:
        return None
    return _REGION_CANONICAL.get(stripped.lower(), stripped)


def _normalize_url(raw: str | None) -> str | None:
    val = _blank_to_none(raw)
    if val is None:
        return None
    return val.rstrip("/")


class InvestorIntakeService:
    def __init__(self, db: Session) -> None:
        self._db = db

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def process_import(self, request: InvestorImportRequest) -> InvestorImportSummary:
        rows = request.rows
        campaign_id = request.campaign_id
        dry_run = request.dry_run

        results: list[RowImportResult] = []
        created_investors = 0
        duplicate_investors = 0
        created_leads = 0
        skipped_leads = 0
        errors = 0

        # Intra-batch dedup tracking (lower-cased)
        seen_emails: dict[str, int] = {}       # email -> investor index in batch
        seen_linkedins: dict[str, int] = {}
        seen_website_names: dict[str, int] = {}

        # Collect new Investor / Lead objects so we can flush once
        new_investors: list[tuple[int, Investor]] = []  # (row_index, investor)
        new_leads: list[tuple[int, Lead]] = []          # (row_index, lead)
        row_results: list[RowImportResult | None] = [None] * len(rows)

        for idx, row in enumerate(rows):
            try:
                norm = self._normalize_row(row)
                dup = self._find_duplicate(norm, seen_emails, seen_linkedins, seen_website_names)

                if dup is not None:
                    inv_id = dup if isinstance(dup, str) else dup.id
                    inv_status = "duplicate"
                    duplicate_investors += 1

                    lead_status, lead_id = self._handle_lead(
                        investor_id=inv_id,
                        campaign_id=campaign_id,
                        dry_run=dry_run,
                        new_leads=new_leads,
                        row_index=idx,
                        is_new_investor=False,
                    )
                    if not dry_run and isinstance(dup, Investor):
                        self._db.add(EventLog(
                            entity_type="investor",
                            entity_id=inv_id,
                            action="investor.duplicate_detected",
                            payload_json={"row_index": idx, "investor_name": norm["investor_name"]},
                        ))

                    row_results[idx] = RowImportResult(
                        row_index=idx,
                        investor_name=norm["investor_name"],
                        investor_status=inv_status,
                        investor_id=inv_id,
                        duplicate_of=inv_id,
                        lead_status=lead_status,
                        lead_id=lead_id,
                        error=None,
                    )
                else:
                    # Track in intra-batch sets
                    if norm.get("contact_email"):
                        seen_emails[norm["contact_email"].lower()] = idx
                    if norm.get("linkedin_url"):
                        seen_linkedins[norm["linkedin_url"].lower()] = idx
                    wn_key = self._website_name_key(norm)
                    if wn_key:
                        seen_website_names[wn_key] = idx

                    if not dry_run:
                        investor = Investor(
                            investor_name=norm["investor_name"],
                            person_name=norm.get("person_name"),
                            role=norm.get("role"),
                            website=norm.get("website"),
                            linkedin_url=norm.get("linkedin_url"),
                            country=norm.get("country"),
                            region=norm.get("region"),
                            stage_focus=norm.get("stage_focus"),
                            thesis_tags=norm.get("thesis_tags"),
                            contact_email=norm.get("contact_email"),
                            contact_confidence=norm.get("contact_confidence"),
                            source=norm.get("source"),
                            notes=norm.get("notes"),
                        )
                        new_investors.append((idx, investor))
                        self._db.add(investor)

                    created_investors += 1
                    row_results[idx] = RowImportResult(
                        row_index=idx,
                        investor_name=norm["investor_name"],
                        investor_status="created",
                        investor_id=None,  # filled after flush
                        duplicate_of=None,
                        lead_status=None,  # filled after flush
                        lead_id=None,
                        error=None,
                    )

            except Exception as exc:  # noqa: BLE001
                errors += 1
                row_results[idx] = RowImportResult(
                    row_index=idx,
                    investor_name=row.investor_name,
                    investor_status="error",
                    investor_id=None,
                    duplicate_of=None,
                    lead_status=None,
                    lead_id=None,
                    error=str(exc),
                )

        if not dry_run:
            if new_investors:
                # Flush to get IDs for new investors before creating leads
                self._db.flush()

                for idx, investor in new_investors:
                    row_results[idx].investor_id = investor.id  # type: ignore[union-attr]
                    self._db.add(EventLog(
                        entity_type="investor",
                        entity_id=investor.id,
                        action="investor.imported",
                        payload_json={"row_index": idx, "investor_name": investor.investor_name},
                    ))

                    if campaign_id is not None:
                        lead = Lead(
                            campaign_id=campaign_id,
                            investor_id=investor.id,
                            status="sourced",
                        )
                        self._db.add(lead)
                        new_leads.append((idx, lead))

                if new_leads:
                    self._db.flush()
                    for idx, lead in new_leads:
                        row_results[idx].lead_status = "created"  # type: ignore[union-attr]
                        row_results[idx].lead_id = lead.id  # type: ignore[union-attr]
                        created_leads += 1
                        self._db.add(EventLog(
                            entity_type="lead",
                            entity_id=lead.id,
                            action="lead.created_from_import",
                            payload_json={
                                "row_index": idx,
                                "campaign_id": campaign_id,
                                "investor_id": lead.investor_id,
                            },
                        ))

            self._db.commit()

        elif dry_run:
            # Dry-run event: single summary log per import
            self._db.add(EventLog(
                entity_type="import",
                entity_id="dry_run",
                action="investor.import_dry_run",
                payload_json={
                    "total_rows": len(rows),
                    "would_create": created_investors,
                    "duplicates": duplicate_investors,
                    "campaign_id": campaign_id,
                },
            ))
            self._db.commit()

            # For dry-run, fill in lead_status for "created" rows
            for result in row_results:
                if result and result.investor_status == "created":
                    result.lead_status = "created" if campaign_id else None

        # Calculate skipped_leads: duplicates with campaign_id where lead already existed
        for result in row_results:
            if result and result.investor_status == "duplicate" and result.lead_status == "skipped":
                skipped_leads += 1
            if result and result.investor_status == "created" and result.lead_status == "created":
                if not dry_run:
                    pass  # already counted above

        # Recount leads from results for consistency
        created_leads = sum(
            1 for r in row_results
            if r and r.lead_status == "created"
        )
        skipped_leads = sum(
            1 for r in row_results
            if r and r.lead_status == "skipped"
        )

        return InvestorImportSummary(
            total_rows=len(rows),
            created_investors=created_investors,
            duplicate_investors=duplicate_investors,
            created_leads=created_leads,
            skipped_leads=skipped_leads,
            errors=errors,
            dry_run=dry_run,
            rows=[r for r in row_results if r is not None],
        )

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _normalize_row(self, row: InvestorImportRow) -> dict:
        return {
            "investor_name": (row.investor_name or "").strip(),
            "person_name": _blank_to_none(row.person_name),
            "role": _blank_to_none(row.role),
            "website": _normalize_url(row.website),
            "linkedin_url": _normalize_url(row.linkedin_url),
            "country": _blank_to_none(row.country),
            "region": _normalize_region(row.region),
            "stage_focus": _blank_to_none(row.stage_focus),
            "thesis_tags": _normalize_thesis_tags(row.thesis_tags),
            "contact_email": (row.contact_email or "").strip().lower() or None,
            "contact_confidence": _blank_to_none(row.contact_confidence),
            "source": _blank_to_none(row.source),
            "notes": _blank_to_none(row.notes),
        }

    def _find_duplicate(
        self,
        norm: dict,
        seen_emails: dict[str, int],
        seen_linkedins: dict[str, int],
        seen_website_names: dict[str, int],
    ) -> Investor | str | None:
        """Return existing Investor from DB, or a sentinel string for intra-batch dups."""
        db = self._db

        email = norm.get("contact_email")
        linkedin = norm.get("linkedin_url")
        name = norm.get("investor_name", "")
        website = norm.get("website")

        # 1. Email dedup — intra-batch first
        if email:
            if email.lower() in seen_emails:
                return f"intra-batch:{seen_emails[email.lower()]}"
            existing = (
                db.query(Investor)
                .filter(func.lower(Investor.contact_email) == email.lower())
                .first()
            )
            if existing:
                return existing

        # 2. LinkedIn dedup
        if linkedin:
            if linkedin.lower() in seen_linkedins:
                return f"intra-batch:{seen_linkedins[linkedin.lower()]}"
            existing = (
                db.query(Investor)
                .filter(func.lower(Investor.linkedin_url) == linkedin.lower())
                .first()
            )
            if existing:
                return existing

        # 3. Website + name dedup
        wn_key = self._website_name_key(norm)
        if wn_key:
            if wn_key in seen_website_names:
                return f"intra-batch:{seen_website_names[wn_key]}"
            if website and name:
                existing = (
                    db.query(Investor)
                    .filter(
                        func.lower(Investor.website) == website.lower(),
                        func.lower(Investor.investor_name) == name.lower(),
                    )
                    .first()
                )
                if existing:
                    return existing

        return None

    def _handle_lead(
        self,
        investor_id: str,
        campaign_id: str | None,
        dry_run: bool,
        new_leads: list,
        row_index: int,
        is_new_investor: bool,
    ) -> tuple[str | None, str | None]:
        """Return (lead_status, lead_id) for a duplicate investor row."""
        if campaign_id is None:
            return None, None

        # Check for existing lead
        existing_lead = (
            self._db.query(Lead)
            .filter(Lead.campaign_id == campaign_id, Lead.investor_id == investor_id)
            .first()
        )
        if existing_lead:
            return "skipped", existing_lead.id

        if dry_run:
            return "created", None

        lead = Lead(campaign_id=campaign_id, investor_id=investor_id, status="sourced")
        self._db.add(lead)
        self._db.flush()
        self._db.add(EventLog(
            entity_type="lead",
            entity_id=lead.id,
            action="lead.created_from_import",
            payload_json={
                "row_index": row_index,
                "campaign_id": campaign_id,
                "investor_id": investor_id,
            },
        ))
        return "created", lead.id

    @staticmethod
    def _website_name_key(norm: dict) -> str | None:
        website = norm.get("website")
        name = norm.get("investor_name", "")
        if website and name:
            return f"{website.lower()}|{name.lower()}"
        return None
