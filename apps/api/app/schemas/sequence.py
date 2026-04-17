from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------------
# SequenceStep
# ---------------------------------------------------------------------------

class SequenceStepCreate(BaseModel):
    step_order: int = Field(ge=1)
    step_type: str = "email"
    delay_days: int = Field(default=0, ge=0)
    subject_template: str | None = None
    body_template: str | None = None
    is_active: bool = True


class SequenceStepUpdate(BaseModel):
    step_order: int | None = Field(default=None, ge=1)
    step_type: str | None = None
    delay_days: int | None = Field(default=None, ge=0)
    subject_template: str | None = None
    body_template: str | None = None
    is_active: bool | None = None


class SequenceStepRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    template_id: str
    step_order: int
    step_type: str
    delay_days: int
    subject_template: str | None
    body_template: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# SequenceTemplate
# ---------------------------------------------------------------------------

class SequenceTemplateCreate(BaseModel):
    name: str
    description: str | None = None
    is_active: bool = True


class SequenceTemplateUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    is_active: bool | None = None


class SequenceTemplateRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# LeadSequenceState
# ---------------------------------------------------------------------------

class EnrollmentRequest(BaseModel):
    template_id: str
    start_now: bool = True


class LeadSequenceStateRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    lead_id: str
    template_id: str
    current_step_order: int
    status: str
    last_step_completed_at: datetime | None
    next_run_at: datetime | None
    stopped_reason: str | None
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Scheduler
# ---------------------------------------------------------------------------

class RunDueResponse(BaseModel):
    processed_count: int
    draft_created_count: int
    skipped_count: int
    stopped_count: int
