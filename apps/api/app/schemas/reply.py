from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NextActionSuggestion(BaseModel):
    action_type: str
    suggested_status: str
    reason: str


class LeadRef(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    status: str


class ReplySyncResponse(BaseModel):
    fetched_count: int
    matched_count: int
    unmatched_count: int
    created_count: int


class ReplyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    lead_id: str | None
    provider: str
    provider_message_id: str | None
    provider_thread_id: str | None
    subject: str | None
    body_snapshot: str | None
    from_email: str | None
    from_name: str | None
    classification: str | None
    # sent_at stores the received timestamp for inbound messages
    sent_at: datetime | None
    created_at: datetime
    updated_at: datetime


class ReplyDetailRead(ReplyRead):
    lead: LeadRef | None = None
    next_action: NextActionSuggestion | None = None
