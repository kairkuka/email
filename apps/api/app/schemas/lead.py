from datetime import datetime

from pydantic import BaseModel, ConfigDict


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


class LeadRead(LeadBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    updated_at: datetime
