"""
Schemas for the investor intake / bulk-import flow.

V1 import is JSON-based (no file upload). Rows map 1:1 to an Investor record.
Extra columns in each row are silently ignored (ConfigDict extra="ignore").
thesis_tags accepts either a comma-separated string or a JSON list.
"""
from pydantic import BaseModel, ConfigDict


class InvestorImportRow(BaseModel):
    """One investor record in the import payload. Extra keys are silently ignored."""

    model_config = ConfigDict(extra="ignore")

    investor_name: str
    person_name: str | None = None
    role: str | None = None
    website: str | None = None
    linkedin_url: str | None = None
    country: str | None = None
    region: str | None = None
    stage_focus: str | None = None
    # Accepts either a comma-separated string ("b2b-saas, fintech") or a list.
    # The intake service normalizes both to list[str].
    thesis_tags: str | list[str] | None = None
    contact_email: str | None = None
    contact_confidence: str | None = None
    source: str | None = None
    notes: str | None = None


class InvestorImportRequest(BaseModel):
    rows: list[InvestorImportRow]
    campaign_id: str | None = None
    # dry_run=True runs normalization + dedup analysis without persisting anything.
    dry_run: bool = False


class RowImportResult(BaseModel):
    row_index: int
    investor_name: str
    # "created" | "duplicate" | "error"
    investor_status: str
    investor_id: str | None = None
    # ID of the existing investor that caused the duplicate match.
    duplicate_of: str | None = None
    # "created" | "skipped" | None (None when no campaign_id was provided)
    lead_status: str | None = None
    lead_id: str | None = None
    error: str | None = None


class InvestorImportSummary(BaseModel):
    total_rows: int
    created_investors: int
    duplicate_investors: int
    created_leads: int
    skipped_leads: int
    errors: int
    dry_run: bool
    rows: list[RowImportResult]
