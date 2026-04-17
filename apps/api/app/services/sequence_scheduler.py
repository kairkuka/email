"""
SequenceScheduler — generates follow-up drafts for enrolled leads.

V1 rules:
- Only drafts are generated; nothing is auto-sent.
- All generated drafts enter the normal pending→approval→send lifecycle.
- The scheduler advances LeadSequenceState when a sequence-linked draft is sent
  (called from the send_draft endpoint after a successful MailService.send_draft).

Stop rules: sequence is halted when lead.status is in STOP_STATUSES or when
enrollment is paused/stopped/completed.
"""
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.draft import Draft
from app.models.event_log import EventLog
from app.models.lead import Lead
from app.models.lead_sequence_state import LeadSequenceState
from app.models.sequence_step import SequenceStep
from app.models.sequence_template import SequenceTemplate

logger = logging.getLogger(__name__)

# Lead statuses that unconditionally stop the sequence.
_STOP_STATUSES = frozenset({
    "replied", "interested", "pass", "bounced", "do_not_contact", "rejected",
})


@dataclass
class RunDueResult:
    processed_count: int
    draft_created_count: int
    skipped_count: int
    stopped_count: int


class SequenceScheduler:
    """Stateless service — receives db per call so it can be used from both
    route handlers and future background jobs."""

    # ------------------------------------------------------------------
    # run_due
    # ------------------------------------------------------------------

    def run_due(self, db: Session, now: datetime | None = None) -> RunDueResult:
        """Process all due active LeadSequenceState rows and generate drafts."""
        now = now or datetime.now(timezone.utc)

        due_states = (
            db.query(LeadSequenceState)
            .filter(
                LeadSequenceState.status == "active",
                LeadSequenceState.next_run_at <= now,
            )
            .all()
        )

        processed = drafted = skipped = stopped = 0

        for state in due_states:
            processed += 1
            outcome = self._process_state(db, state, now)
            if outcome == "drafted":
                drafted += 1
            elif outcome == "skipped":
                skipped += 1
            elif outcome == "stopped":
                stopped += 1

        db.commit()
        return RunDueResult(
            processed_count=processed,
            draft_created_count=drafted,
            skipped_count=skipped,
            stopped_count=stopped,
        )

    # ------------------------------------------------------------------
    # advance_after_send — called from send_draft endpoint
    # ------------------------------------------------------------------

    def advance_after_send(self, db: Session, draft: Draft) -> None:
        """Advance LeadSequenceState after the draft for its step is sent."""
        if not draft.sequence_state_id:
            return

        state = db.get(LeadSequenceState, draft.sequence_state_id)
        if state is None or state.status != "active":
            return

        now = datetime.now(timezone.utc)
        state.last_step_completed_at = now

        next_step = self._next_active_step(db, state.template_id, state.current_step_order)

        if next_step:
            state.current_step_order = next_step.step_order
            state.next_run_at = now + timedelta(days=next_step.delay_days)
            logger.info(
                "Sequence state %s advanced to step %d, due %s",
                state.id, next_step.step_order, state.next_run_at,
            )
        else:
            state.status = "completed"
            state.next_run_at = None
            db.add(EventLog(
                entity_type="lead_sequence_state",
                entity_id=state.id,
                action="sequence.completed",
                payload_json={"final_step_order": draft.sequence_state_id and state.current_step_order},
            ))
            logger.info("Sequence state %s completed.", state.id)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _process_state(self, db: Session, state: LeadSequenceState, now: datetime) -> str:
        lead = db.get(Lead, state.lead_id)
        if lead is None:
            state.status = "stopped"
            state.stopped_reason = "lead_not_found"
            return "stopped"

        # Check stop rules based on lead status
        if lead.status in _STOP_STATUSES:
            state.status = "stopped"
            state.stopped_reason = f"lead_status_{lead.status}"
            db.add(EventLog(
                entity_type="lead_sequence_state",
                entity_id=state.id,
                action="sequence.stopped",
                payload_json={"reason": state.stopped_reason, "lead_status": lead.status},
            ))
            return "stopped"

        # Check template still active
        template = db.get(SequenceTemplate, state.template_id)
        if template is None or not template.is_active:
            state.status = "stopped"
            state.stopped_reason = "template_inactive"
            db.add(EventLog(
                entity_type="lead_sequence_state",
                entity_id=state.id,
                action="sequence.stopped",
                payload_json={"reason": "template_inactive"},
            ))
            return "stopped"

        # Check current step exists and is active
        step = self._get_step(db, state.template_id, state.current_step_order)
        if step is None:
            # No active step at current order → sequence is done
            state.status = "completed"
            state.next_run_at = None
            db.add(EventLog(
                entity_type="lead_sequence_state",
                entity_id=state.id,
                action="sequence.completed",
                payload_json={"reason": "no_active_step_at_order", "step_order": state.current_step_order},
            ))
            return "skipped"

        # Block if an unresolved draft for this state already exists
        existing_draft = (
            db.query(Draft)
            .filter(
                Draft.sequence_state_id == state.id,
                Draft.approval_status.in_(["pending", "approved"]),
            )
            .first()
        )
        if existing_draft:
            return "skipped"

        # Create the draft
        draft = Draft(
            lead_id=state.lead_id,
            subject=step.subject_template,
            body=step.body_template,
            approval_status="pending",
            variant=f"step_{step.step_order}",
            sequence_state_id=state.id,
        )
        db.add(draft)
        db.flush()  # get draft.id for EventLog

        db.add(EventLog(
            entity_type="lead_sequence_state",
            entity_id=state.id,
            action="sequence.step_draft_created",
            payload_json={
                "step_order": step.step_order,
                "draft_id": draft.id,
                "lead_id": state.lead_id,
            },
        ))
        return "drafted"

    def _get_step(
        self, db: Session, template_id: str, step_order: int
    ) -> SequenceStep | None:
        return (
            db.query(SequenceStep)
            .filter(
                SequenceStep.template_id == template_id,
                SequenceStep.step_order == step_order,
                SequenceStep.is_active.is_(True),
            )
            .first()
        )

    def _next_active_step(
        self, db: Session, template_id: str, after_order: int
    ) -> SequenceStep | None:
        return (
            db.query(SequenceStep)
            .filter(
                SequenceStep.template_id == template_id,
                SequenceStep.step_order > after_order,
                SequenceStep.is_active.is_(True),
            )
            .order_by(SequenceStep.step_order)
            .first()
        )
