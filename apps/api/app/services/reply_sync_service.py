"""
ReplySyncService — fetches inbound messages from the provider, deduplicates,
matches to existing Leads, persists, classifies, and updates Lead state.

Matching strategy (V1, conservative):
  1. Exact provider_thread_id match against an existing outbound Message row.
  2. Fallback: investor contact_email matches the from_email of the reply, and
     the investor has at least one Lead with status "sent" or "contacted".
     Only applied if a single unambiguous Lead is found.
  3. Otherwise: store with lead_id=None (unmatched).

Unmatched messages are persisted so they can be reviewed and manually linked.
"""
import logging
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.event_log import EventLog
from app.models.investor import Investor
from app.models.lead import Lead
from app.models.message import Message
from app.services.mail_providers.base import InboundMessage, MailProvider
from app.services.reply_classifier import ReplyClassifier

logger = logging.getLogger(__name__)

# Lead statuses that indicate we actively reached out — safe to auto-link
_ACTIVE_STATUSES = {"sent", "contacted"}


@dataclass
class SyncResult:
    fetched_count: int
    matched_count: int
    unmatched_count: int
    created_count: int


class ReplySyncService:
    def __init__(self, db: Session, provider: MailProvider, classifier: ReplyClassifier) -> None:
        self._db = db
        self._provider = provider
        self._classifier = classifier

    def sync(self, max_results: int = 50) -> SyncResult:
        """
        Fetch recent inbox messages, deduplicate, match, persist, and update lead state.
        All DB writes are committed together at the end.
        """
        inbound_messages = self._provider.fetch_inbox_messages(max_results=max_results)
        fetched = len(inbound_messages)
        matched = 0
        unmatched = 0
        created = 0

        for msg in inbound_messages:
            if self._already_synced(msg.provider_message_id):
                continue

            lead_id = self._match_lead(msg)
            classification = self._classifier.classify(msg.subject, msg.body_preview)

            self._persist_inbound(msg, lead_id, classification)
            created += 1

            if lead_id:
                matched += 1
                self._update_lead(lead_id, msg, classification)
            else:
                unmatched += 1

        try:
            self._db.commit()
        except Exception as exc:
            self._db.rollback()
            logger.error("Reply sync DB commit failed: %s", exc)
            raise

        return SyncResult(
            fetched_count=fetched,
            matched_count=matched,
            unmatched_count=unmatched,
            created_count=created,
        )

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _already_synced(self, provider_message_id: str) -> bool:
        """True if an inbound Message row with this provider_message_id exists."""
        return (
            self._db.query(Message)
            .filter(
                Message.provider_message_id == provider_message_id,
                Message.direction == "inbound",
            )
            .first()
        ) is not None

    def _match_lead(self, msg: InboundMessage) -> str | None:
        # Strategy 1: thread_id match against an existing outbound message
        if msg.provider_thread_id:
            outbound = (
                self._db.query(Message)
                .filter(
                    Message.provider_thread_id == msg.provider_thread_id,
                    Message.direction == "outbound",
                    Message.lead_id.isnot(None),
                )
                .first()
            )
            if outbound:
                return outbound.lead_id

        # Strategy 2: sender email → investor → single active lead
        if msg.from_email:
            investor = (
                self._db.query(Investor)
                .filter(func.lower(Investor.contact_email) == msg.from_email.lower())
                .first()
            )
            if investor:
                active_leads = (
                    self._db.query(Lead)
                    .filter(
                        Lead.investor_id == investor.id,
                        Lead.status.in_(_ACTIVE_STATUSES),
                    )
                    .order_by(Lead.last_contact_at.desc())
                    .all()
                )
                if len(active_leads) == 1:
                    return active_leads[0].id

        return None

    def _persist_inbound(
        self, msg: InboundMessage, lead_id: str | None, classification: str
    ) -> Message:
        message = Message(
            lead_id=lead_id,
            provider="outlook",
            provider_message_id=msg.provider_message_id,
            provider_thread_id=msg.provider_thread_id,
            direction="inbound",
            subject=msg.subject,
            body_snapshot=msg.body_preview,
            sent_at=msg.received_at,
            from_email=msg.from_email,
            from_name=msg.from_name,
            classification=classification,
        )
        self._db.add(message)
        self._db.flush()  # get message.id for event log
        self._db.add(
            EventLog(
                entity_type="message",
                entity_id=message.id,
                action="message.inbound_synced",
                payload_json={
                    "from_email": msg.from_email,
                    "subject": msg.subject,
                    "classification": classification,
                    "lead_id": lead_id,
                },
            )
        )
        return message

    def _update_lead(self, lead_id: str, msg: InboundMessage, classification: str) -> None:
        lead = self._db.get(Lead, lead_id)
        if lead is None:
            return

        prev_status = lead.status
        now = datetime.now(timezone.utc)
        lead.status = "replied"
        lead.last_contact_at = now

        self._db.add_all([
            EventLog(
                entity_type="lead",
                entity_id=lead_id,
                action="lead.status_changed",
                payload_json={"from": prev_status, "to": "replied"},
            ),
            EventLog(
                entity_type="lead",
                entity_id=lead_id,
                action="reply.matched",
                payload_json={
                    "from_email": msg.from_email,
                    "classification": classification,
                },
            ),
        ])
