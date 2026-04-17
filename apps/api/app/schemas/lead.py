from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.reply import NextActionSuggestion


# Minimal nested refs included in LeadRead so callers don't need extra lookups.
class CampaignRef(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str


class InvestorRef(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    investor_name: str
    person_name: str | None = None
    contact_email: str | None = None


class LeadBase(BaseModel):
    campaign_id: str
    investor_id: str
    fit_score: float | None = None
    fit_reason: str | None = None
    status: str = "new"
    owner: str | None = None
    last_contact_at: datetime | None = None
    next_followup_at: datetime | None = None


class LeadCreate(LeadBase):
    pass


class LeadUpdate(BaseModel):
    fit_score: float | None = None
    fit_reason: str | None = None
    status: str | None = None
    owner: str | None = None
    last_contact_at: datetime | None = None
    next_followup_at: datetime | None = None


class LeadRead(LeadBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    updated_at: datetime
    campaign: CampaignRef | None = None
    investor: InvestorRef | None = None


# ------------------------------------------------------------------
# Scoring batch
# ------------------------------------------------------------------


class ScoreBatchRequest(BaseModel):
    lead_ids: list[str]


class ScoreBatchResponse(BaseModel):
    requested_count: int
    updated_count: int
    skipped_count: int


# ------------------------------------------------------------------
# Lead detail (extended read with intelligence fields)
# ------------------------------------------------------------------


class LeadDetailRead(LeadRead):
    """Extended read that includes counts, region key, and latest next-action."""

    region_key: str | None = None
    draft_count: int = 0
    outbound_count: int = 0
    inbound_count: int = 0
    active_sequence_state_id: str | None = None
    latest_next_action: NextActionSuggestion | None = None
