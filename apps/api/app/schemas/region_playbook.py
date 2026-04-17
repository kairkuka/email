from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_validator

SUPPORTED_REGION_KEYS: frozenset[str] = frozenset(
    {"MENA", "Southeast Asia", "Central Asia", "Europe", "US"}
)


class RegionPlaybookCreate(BaseModel):
    region_key: str
    display_name: str
    tone: str | None = None
    opening_style: str | None = None
    proof_points: list[str] | None = None
    cta_style: str | None = None
    objection_notes: str | None = None
    scoring_notes: str | None = None
    is_active: bool = True

    @field_validator("region_key")
    @classmethod
    def _validate_region_key(cls, v: str) -> str:
        if v not in SUPPORTED_REGION_KEYS:
            raise ValueError(
                f"region_key must be one of: {sorted(SUPPORTED_REGION_KEYS)}"
            )
        return v


class RegionPlaybookUpdate(BaseModel):
    display_name: str | None = None
    tone: str | None = None
    opening_style: str | None = None
    proof_points: list[str] | None = None
    cta_style: str | None = None
    objection_notes: str | None = None
    scoring_notes: str | None = None
    is_active: bool | None = None


class RegionPlaybookRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    region_key: str
    display_name: str
    tone: str | None
    opening_style: str | None
    proof_points: list[str] | None
    cta_style: str | None
    objection_notes: str | None
    scoring_notes: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class PreviewDraftRequest(BaseModel):
    region_key: str
    lead_id: str | None = None
    investor_name: str | None = None
    person_name: str | None = None
    campaign_name: str | None = None


class PreviewDraftResponse(BaseModel):
    subject: str
    body: str
    region_key: str | None
    playbook_id: str | None = None
    playbook_display_name: str | None = None
    tone: str | None = None
    opening_style: str | None = None
    cta_style: str | None = None
