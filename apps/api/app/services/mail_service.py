"""
MailService — orchestrates the outbound send pipeline.

Route handlers stay thin (validate → call service → return response).
All DB writes, Lead/Draft state updates, and EventLog entries live here.
"""
import logging
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.draft import Draft
from app.models.event_log import EventLog
from app.models.lead import Lead
from app.models.message import Message
from app.services.mail_providers.base import MailProvider, ProviderError, SendResult

logger = logging.getLogger(__name__)


class SendError(Exception):
    """Application-level send failure.  Carries an HTTP-style status code."""

    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.status_code = status_code


@dataclass
class SentDraftResult:
    message_id: str
    lead_id: str
    provider: str
    provider_message_id: str | None
    provider_thread_id: str | None
    sent_at: datetime


class MailService:
    def __init__(self, db: Session, provider: MailProvider) -> None:
        self._db = db
        self._provider = provider

    def send_draft(self, draft_id: str) -> SentDraftResult:
        """
        Validate → call provider → persist in a single transaction.

        Provider call is outside the transaction deliberately: if the email
        is sent but the DB write fails, the error is logged and re-raised
        (the caller gets a 500, the email was still sent).  This is an
        acceptable V1 trade-off; a proper at-least-once retry queue is deferred.
        """
        draft, lead, to_email = self._validate(draft_id)

        # -- Provider call (outside transaction) -------------------------------
        result: SendResult = self._call_provider(to_email, draft.subject, draft.body)

        # -- Persist all changes atomically ------------------------------------
        now = datetime.now(timezone.utc)
        prev_lead_status = lead.status
        try:
            message = self._record_message(lead.id, draft, result, now)
            self._update_lead(lead, now)
            self._update_draft(draft)
            self._log_events(draft, lead, message, prev_lead_status)
            self._db.commit()
        except Exception as exc:
            self._db.rollback()
            logger.error("DB write failed after successful provider send: %s", exc)
            raise SendError(
                "Email was sent but failed to record in database. Contact support.",
                status_code=500,
            ) from exc

        self._db.refresh(message)
        return SentDraftResult(
            message_id=message.id,
            lead_id=lead.id,
            provider=result.provider,
            provider_message_id=result.provider_message_id,
            provider_thread_id=result.provider_thread_id,
            sent_at=result.sent_at,
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _validate(self, draft_id: str) -> tuple[Draft, Lead, str]:
        draft = self._db.get(Draft, draft_id)
        if draft is None:
            raise SendError("Draft not found.", status_code=404)
        if not draft.subject or not draft.body:
            raise SendError(
                "Draft must have both subject and body before sending.", status_code=422
            )
        if draft.approval_status == "sent":
            raise SendError("Draft has already been sent.", status_code=409)

        lead = self._db.get(Lead, draft.lead_id)
        if lead is None:
            raise SendError("Lead linked to this draft not found.", status_code=404)

        from app.models.investor import Investor

        investor = self._db.get(Investor, lead.investor_id)
        if investor is None or not investor.contact_email:
            raise SendError(
                "Investor linked to this lead has no contact_email.", status_code=422
            )

        return draft, lead, investor.contact_email

    def _call_provider(self, to_email: str, subject: str, body: str) -> SendResult:
        try:
            return self._provider.send_email(to_email=to_email, subject=subject, body=body)
        except ProviderError as exc:
            logger.error("Provider error during send: %s", exc)
            raise SendError(str(exc), status_code=502) from exc

    def _record_message(
        self, lead_id: str, draft: Draft, result: SendResult, now: datetime
    ) -> Message:
        message = Message(
            lead_id=lead_id,
            provider=result.provider,
            provider_message_id=result.provider_message_id,
            provider_thread_id=result.provider_thread_id,
            direction="outbound",
            subject=draft.subject,
            body_snapshot=draft.body,
            sent_at=result.sent_at,
        )
        self._db.add(message)
        self._db.flush()  # get message.id before logging
        return message

    def _update_lead(self, lead: Lead, now: datetime) -> None:
        lead.status = "sent"
        lead.last_contact_at = now

    def _update_draft(self, draft: Draft) -> None:
        draft.approval_status = "sent"

    def _log_events(
        self, draft: Draft, lead: Lead, message: Message, prev_lead_status: str
    ) -> None:
        entries = [
            EventLog(
                entity_type="draft",
                entity_id=draft.id,
                action="draft.sent",
                payload_json={"lead_id": lead.id, "subject": draft.subject},
            ),
            EventLog(
                entity_type="lead",
                entity_id=lead.id,
                action="lead.status_changed",
                payload_json={"from": prev_lead_status, "to": "sent"},
            ),
            EventLog(
                entity_type="message",
                entity_id=message.id,
                action="message.created",
                payload_json={
                    "provider": message.provider,
                    "provider_message_id": message.provider_message_id,
                },
            ),
        ]
        self._db.add_all(entries)
