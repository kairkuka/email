from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base_model import TimestampedModel

if TYPE_CHECKING:
    from app.models.lead import Lead


class Message(TimestampedModel):
    __tablename__ = "messages"

    # nullable to support unmatched inbound replies (lead not yet identified)
    lead_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("leads.id"), nullable=True, index=True
    )
    # provider: outlook | gmail | smtp (future)
    provider: Mapped[str] = mapped_column(String, nullable=False)
    provider_message_id: Mapped[str | None] = mapped_column(String, nullable=True)
    provider_thread_id: Mapped[str | None] = mapped_column(String, nullable=True)
    # direction: outbound | inbound
    direction: Mapped[str] = mapped_column(String, nullable=False)
    subject: Mapped[str | None] = mapped_column(String, nullable=True)
    body_snapshot: Mapped[str | None] = mapped_column(Text, nullable=True)
    # timestamp: sent_at for outbound, received_at for inbound
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # inbound-only fields
    from_email: Mapped[str | None] = mapped_column(String, nullable=True)
    from_name: Mapped[str | None] = mapped_column(String, nullable=True)
    # reply classification result (interested | maybe_later | pass | etc.)
    classification: Mapped[str | None] = mapped_column(String, nullable=True)

    lead: Mapped["Lead | None"] = relationship("Lead", back_populates="messages")
