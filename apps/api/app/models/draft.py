from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base_model import TimestampedModel

if TYPE_CHECKING:
    from app.models.lead import Lead


class Draft(TimestampedModel):
    __tablename__ = "drafts"

    lead_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("leads.id"), nullable=False, index=True
    )
    subject: Mapped[str | None] = mapped_column(String, nullable=True)
    body: Mapped[str | None] = mapped_column(Text, nullable=True)
    variant: Mapped[str | None] = mapped_column(String, nullable=True)
    # approval_status: pending | approved | rejected | sent
    approval_status: Mapped[str] = mapped_column(
        String, nullable=False, default="pending"
    )
    # set by the sequence scheduler when this draft was generated for a sequence step
    sequence_state_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("lead_sequence_states.id"), nullable=True, index=True
    )

    lead: Mapped["Lead"] = relationship("Lead", back_populates="drafts")
