"""
Sequence template CRUD, step management, and run-due trigger.
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.v1.deps import Pagination, get_sequence_scheduler
from app.db.session import get_db
from app.models.event_log import EventLog
from app.models.lead_sequence_state import LeadSequenceState
from app.models.sequence_step import SequenceStep
from app.models.sequence_template import SequenceTemplate
from app.schemas.common import Page
from app.schemas.sequence import (
    RunDueResponse,
    SequenceStepCreate,
    SequenceStepRead,
    SequenceStepUpdate,
    SequenceTemplateCreate,
    SequenceTemplateRead,
    SequenceTemplateUpdate,
)
from app.services.sequence_scheduler import SequenceScheduler

router = APIRouter()


# ---------------------------------------------------------------------------
# Template helpers
# ---------------------------------------------------------------------------

def _get_template_or_404(db: Session, sequence_id: str) -> SequenceTemplate:
    t = db.get(SequenceTemplate, sequence_id)
    if t is None:
        raise HTTPException(status_code=404, detail="Sequence template not found")
    return t


def _get_step_or_404(db: Session, step_id: str) -> SequenceStep:
    s = db.get(SequenceStep, step_id)
    if s is None:
        raise HTTPException(status_code=404, detail="Sequence step not found")
    return s


# ---------------------------------------------------------------------------
# Template CRUD
# ---------------------------------------------------------------------------

@router.post("", response_model=SequenceTemplateRead, status_code=201)
def create_sequence(body: SequenceTemplateCreate, db: Session = Depends(get_db)) -> SequenceTemplate:
    template = SequenceTemplate(**body.model_dump())
    db.add(template)
    db.commit()
    db.refresh(template)
    return template


@router.get("", response_model=Page[SequenceTemplateRead])
def list_sequences(
    is_active: bool | None = None,
    pagination: Pagination = Depends(),
    db: Session = Depends(get_db),
) -> Page[SequenceTemplateRead]:
    q = db.query(SequenceTemplate)
    if is_active is not None:
        q = q.filter(SequenceTemplate.is_active == is_active)
    total = q.count()
    items = (
        q.order_by(SequenceTemplate.created_at.desc())
        .offset(pagination.offset)
        .limit(pagination.limit)
        .all()
    )
    return Page(items=items, total=total, limit=pagination.limit, offset=pagination.offset)


@router.get("/{sequence_id}", response_model=SequenceTemplateRead)
def get_sequence(sequence_id: str, db: Session = Depends(get_db)) -> SequenceTemplate:
    return _get_template_or_404(db, sequence_id)


@router.patch("/{sequence_id}", response_model=SequenceTemplateRead)
def update_sequence(
    sequence_id: str,
    body: SequenceTemplateUpdate,
    db: Session = Depends(get_db),
) -> SequenceTemplate:
    template = _get_template_or_404(db, sequence_id)
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(template, key, value)
    db.commit()
    db.refresh(template)
    return template


@router.delete("/{sequence_id}", status_code=204)
def delete_sequence(sequence_id: str, db: Session = Depends(get_db)) -> None:
    template = _get_template_or_404(db, sequence_id)
    active_enrollments = (
        db.query(LeadSequenceState)
        .filter(
            LeadSequenceState.template_id == sequence_id,
            LeadSequenceState.status.in_(["active", "paused"]),
        )
        .count()
    )
    if active_enrollments > 0:
        raise HTTPException(
            status_code=409,
            detail=f"Cannot delete: template has {active_enrollments} active/paused enrollment(s). Stop them first.",
        )
    db.delete(template)
    db.commit()


# ---------------------------------------------------------------------------
# Step management (under /{sequence_id}/steps)
# ---------------------------------------------------------------------------

@router.post("/{sequence_id}/steps", response_model=SequenceStepRead, status_code=201)
def add_step(
    sequence_id: str,
    body: SequenceStepCreate,
    db: Session = Depends(get_db),
) -> SequenceStep:
    _get_template_or_404(db, sequence_id)
    # Enforce unique step_order within template
    existing = (
        db.query(SequenceStep)
        .filter(
            SequenceStep.template_id == sequence_id,
            SequenceStep.step_order == body.step_order,
        )
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=409,
            detail=f"Step order {body.step_order} already exists in this template.",
        )
    step = SequenceStep(template_id=sequence_id, **body.model_dump())
    db.add(step)
    db.commit()
    db.refresh(step)
    return step


@router.get("/{sequence_id}/steps", response_model=list[SequenceStepRead])
def list_steps(sequence_id: str, db: Session = Depends(get_db)) -> list[SequenceStep]:
    _get_template_or_404(db, sequence_id)
    return (
        db.query(SequenceStep)
        .filter(SequenceStep.template_id == sequence_id)
        .order_by(SequenceStep.step_order)
        .all()
    )


# ---------------------------------------------------------------------------
# run-due
# ---------------------------------------------------------------------------

@router.post("/run-due", response_model=RunDueResponse)
def run_due(
    db: Session = Depends(get_db),
    scheduler: SequenceScheduler = Depends(get_sequence_scheduler),
) -> RunDueResponse:
    """
    Process all LeadSequenceState rows that are due.
    Creates pending drafts for eligible leads — does NOT auto-send.
    Safe to call repeatedly; already-processed states are idempotent.
    """
    result = scheduler.run_due(db)
    return RunDueResponse(
        processed_count=result.processed_count,
        draft_created_count=result.draft_created_count,
        skipped_count=result.skipped_count,
        stopped_count=result.stopped_count,
    )
