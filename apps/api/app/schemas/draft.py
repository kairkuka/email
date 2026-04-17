from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DraftCreate(BaseModel):
    lead_id: str
    subject: str | None = None
    body: str | None = None
    variant: str | None = None
    approval_status: str = "pending"


class DraftUpdate(BaseModel):
    subject: str | None = None
    body: str | None = None
    variant: str | None = None
    approval_status: str | None = None


class DraftRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    lead_id: str
    subject: str | None
    body: str | None
    variant: str | None
    approval_status: str
    sequence_state_id: str | None = None
    created_at: datetime
    updated_at: datetime
