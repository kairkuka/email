"""
Lead sequence enrollment and state control.

Routes are registered without a router prefix so they can use the exact paths
required by the spec:
  POST /leads/{lead_id}/sequence-enrollment
  GET  /lead-sequences/{id}
  POST /lead-sequences/{id}/pause
  POST /lead-sequences/{id}/resume
  POST /lead-sequences/{id}/stop
"""
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.event_log import EventLog
from app.models.lead import Lead
from app.models.lead_sequence_state import LeadSequenceState
from app.models.sequence_step import SequenceStep
from app.models.sequence_template import SequenceTemplate
from app.schemas.sequence import EnrollmentRequest, LeadSequenceStateRead

router = APIRouter()


def _get_state_or_404(db: Session, state_id: str) -> LeadSequenceState:
    state = db.get(LeadSequenceState, state_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Lead sequence enrollment not found")
    return state


def _first_active_step(db: Session, template_id: str) -> SequenceStep | None:
    return (
        db.query(SequenceStep)
        .filter(
            SequenceStep.template_id == template_id,
            SequenceStep.is_active.is_(True),
        )
        .order_by(SequenceStep.step_order)
        .first()
    )


# ---------------------------------------------------------------------------
# Enrollment
# ---------------------------------------------------------------------------

@router.post("/leads/{lead_id}/sequence-enrollment", response_model=LeadSequenceStateRead, status_code=201)
def enroll_lead(
    lead_id: str,
    body: EnrollmentRequest,
    db: Session = Depends(get_db),
) -> LeadSequenceState:
    lead = db.get(Lead, lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")

    template = db.get(SequenceTemplate, body.template_id)
    if template is None:
        raise HTTPException(status_code=404, detail="Sequence template not found")
    if not template.is_active:
        raise HTTPException(status_code=422, detail="Cannot enroll in inactive sequence template.")

    first_step = _first_active_step(db, body.template_id)
    if first_step is None:
        raise HTTPException(
            status_code=422,
            detail="Template has no active steps — add at least one active step before enrolling.",
        )

    # Prevent duplicate active/paused enrollment for same lead + template
    existing = (
        db.query(LeadSequenceState)
        .filter(
            LeadSequenceState.lead_id == lead_id,
            LeadSequenceState.template_id == body.template_id,
            LeadSequenceState.status.in_(["active", "paused"]),
        )
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=409,
            detail="Lead is already enrolled in this sequence (active or paused). Stop it first to re-enroll.",
        )

    now = datetime.now(timezone.utc)
    delay = first_step.delay_days
    next_run_at = now if body.start_now else now + timedelta(days=delay)

    state = LeadSequenceState(
        lead_id=lead_id,
        template_id=body.template_id,
        current_step_order=first_step.step_order,
        status="active",
        next_run_at=next_run_at,
    )
    db.add(state)
    db.flush()

    db.add(EventLog(
        entity_type="lead_sequence_state",
        entity_id=state.id,
        action="sequence.enrolled",
        payload_json={
            "template_id": body.template_id,
            "first_step_order": first_step.step_order,
            "next_run_at": next_run_at.isoformat(),
        },
    ))
    db.commit()
    db.refresh(state)
    return state


# ---------------------------------------------------------------------------
# State read
# ---------------------------------------------------------------------------

@router.get("/lead-sequences/{state_id}", response_model=LeadSequenceStateRead)
def get_enrollment(state_id: str, db: Session = Depends(get_db)) -> LeadSequenceState:
    return _get_state_or_404(db, state_id)


# ---------------------------------------------------------------------------
# State control
# ---------------------------------------------------------------------------

@router.post("/lead-sequences/{state_id}/pause", response_model=LeadSequenceStateRead)
def pause_enrollment(state_id: str, db: Session = Depends(get_db)) -> LeadSequenceState:
    state = _get_state_or_404(db, state_id)
    if state.status != "active":
        raise HTTPException(
            status_code=409, detail=f"Cannot pause: enrollment is '{state.status}'."
        )
    state.status = "paused"
    db.add(EventLog(
        entity_type="lead_sequence_state",
        entity_id=state.id,
        action="sequence.paused",
        payload_json={"lead_id": state.lead_id},
    ))
    db.commit()
    db.refresh(state)
    return state


@router.post("/lead-sequences/{state_id}/resume", response_model=LeadSequenceStateRead)
def resume_enrollment(state_id: str, db: Session = Depends(get_db)) -> LeadSequenceState:
    state = _get_state_or_404(db, state_id)
    if state.status != "paused":
        raise HTTPException(
            status_code=409, detail=f"Cannot resume: enrollment is '{state.status}'."
        )
    state.status = "active"
    db.add(EventLog(
        entity_type="lead_sequence_state",
        entity_id=state.id,
        action="sequence.resumed",
        payload_json={"lead_id": state.lead_id},
    ))
    db.commit()
    db.refresh(state)
    return state


@router.post("/lead-sequences/{state_id}/stop", response_model=LeadSequenceStateRead)
def stop_enrollment(state_id: str, db: Session = Depends(get_db)) -> LeadSequenceState:
    state = _get_state_or_404(db, state_id)
    if state.status in ("stopped", "completed"):
        raise HTTPException(
            status_code=409, detail=f"Enrollment is already '{state.status}'."
        )
    state.status = "stopped"
    state.stopped_reason = "manual"
    db.add(EventLog(
        entity_type="lead_sequence_state",
        entity_id=state.id,
        action="sequence.stopped",
        payload_json={"reason": "manual", "lead_id": state.lead_id},
    ))
    db.commit()
    db.refresh(state)
    return state
