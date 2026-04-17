from datetime import datetime

from pydantic import BaseModel, ConfigDict


class MessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    lead_id: str
    provider: str
    provider_message_id: str | None
    provider_thread_id: str | None
    direction: str
    subject: str | None
    body_snapshot: str | None
    sent_at: datetime | None
    created_at: datetime
    updated_at: datetime


class SendResponse(BaseModel):
    message_id: str
    lead_id: str
    provider: str
    provider_message_id: str | None
    provider_thread_id: str | None
    sent_at: datetime
