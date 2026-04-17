from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DiscoverySearchCreate(BaseModel):
    query_name: str
    campaign_id: str | None = None
    region: str | None = None
    country: str | None = None
    thesis: str | None = None
    stage: str | None = None
    source_type: str = "mock"


class DiscoverySearchRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    query_name: str
    campaign_id: str | None
    region: str | None
    country: str | None
    thesis: str | None
    stage: str | None
    source_type: str
    status: str
    result_count: int
    created_at: datetime
    updated_at: datetime


class DiscoveryResultRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    search_id: str
    external_id: str | None
    investor_name: str
    person_name: str | None
    role: str | None
    website: str | None
    linkedin_url: str | None
    country: str | None
    region: str | None
    stage_focus: str | None
    thesis_tags: list[str] | None
    contact_email: str | None
    contact_confidence: str | None
    source: str | None
    source_url: str | None
    notes: str | None
    raw_payload_json: dict | None
    review_status: str
    created_at: datetime
    updated_at: datetime


class DiscoveryResultUpdate(BaseModel):
    review_status: str | None = None
    notes: str | None = None


class DiscoveryRunResponse(BaseModel):
    search_id: str
    status: str
    new_results: int
    duplicate_results: int
    total_results: int


class DiscoveryPromoteResponse(BaseModel):
    result_id: str
    investor_status: str  # "created" | "duplicate"
    investor_id: str | None
    lead_status: str | None  # "created" | "skipped" | None
    lead_id: str | None
    campaign_id: str | None


class BulkPromoteRequest(BaseModel):
    result_ids: list[str]


class BulkPromoteResponse(BaseModel):
    requested: int
    promoted: int
    skipped: int
    results: list[DiscoveryPromoteResponse]


class DiscoverySourceInfo(BaseModel):
    source_type: str
    display_name: str
    description: str
    active: bool
