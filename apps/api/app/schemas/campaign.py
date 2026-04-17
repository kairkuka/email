from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CampaignBase(BaseModel):
    name: str
    region: str | None = None
    country: str | None = None
    stage: str | None = None
    thesis: str | None = None
    status: str = "draft"
    send_cap_daily: int = 10


class CampaignCreate(CampaignBase):
    pass


class CampaignRead(CampaignBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    updated_at: datetime
