from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base_model import TimestampedModel

if TYPE_CHECKING:
    from app.models.lead import Lead
    from app.models.sequence_template import SequenceTemplate


class LeadSequenceState(TimestampedModel):
    __tablename__ = "lead_sequence_states"

    lead_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("leads.id"), nullable=False, index=True
    )
    template_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("sequence_templates.id"), nullable=False, index=True
    )
    current_step_order: Mapped[int] = mapped_column(Integer, nullable=False)
    # status: active | paused | stopped | completed
    status: Mapped[str] = mapped_column(String, nullable=False, default="active")
    last_step_completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    next_run_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    stopped_reason: Mapped[str | None] = mapped_column(String, nullable=True)

    lead: Mapped["Lead"] = relationship("Lead")
    template: Mapped["SequenceTemplate"] = relationship(
        "SequenceTemplate", back_populates="enrollments"
    )
