from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_validator


class CampaignBase(BaseModel):
    name: str
    region: str | None = None
    country: str | None = None
    stage: str | None = None
    thesis: str | None = None
    status: str = "draft"
    send_cap_daily: int = 10

    @field_validator("send_cap_daily")
    @classmethod
    def _positive(cls, v: int) -> int:
        if v < 1:
            raise ValueError("send_cap_daily must be at least 1")
        return v


class CampaignCreate(CampaignBase):
    pass


class CampaignUpdate(BaseModel):
    name: str | None = None
    region: str | None = None
    country: str | None = None
    stage: str | None = None
    thesis: str | None = None
    status: str | None = None
    send_cap_daily: int | None = None

    @field_validator("send_cap_daily")
    @classmethod
    def _positive(cls, v: int | None) -> int | None:
        if v is not None and v < 1:
            raise ValueError("send_cap_daily must be at least 1")
        return v


class CampaignRead(CampaignBase):
    model_config = ConfigDict(from_attributes=True)

    id: str
    created_at: datetime
    updated_at: datetime
