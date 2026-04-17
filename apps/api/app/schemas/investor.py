from datetime import datetime
from typing import List

from pydantic import BaseModel, ConfigDict


class InvestorBase(BaseModel):
    investor_name: str
    person_name: str | None = None
    role: str | None = None
    website: str | None = None
    linkedin_url: str | None = None
    country: str | None = None
    region: str | None = None
    stage_focus: str | None = None
    thesis_tags: List[str] | None = None
    contact_email: str | None = None
    contact_confidence: str | None = None
    source: str | None = None
    notes: str | None = None


class InvestorCreate(InvestorBase):
    pass


class InvestorUpdate(BaseModel):
    investor_name: str | None = None
    person_name: str | None = None
    role: str | None = None
    website: str | None = None
    linkedin_url: str | None = None
    country: str | None = None
    region: str | None = None
    stage_focus: str | None = None
    thesis_tags: List[str] | None = None
    contact_email: str | None = None
    contact_confidence: str | None = None
    source: str | None = None
    notes: str | None = None


class InvestorRead(InvestorBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    updated_at: datetime
