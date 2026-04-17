from datetime import datetime

from pydantic import BaseModel, ConfigDict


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
