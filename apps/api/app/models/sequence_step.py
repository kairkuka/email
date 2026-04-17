from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base_model import TimestampedModel

if TYPE_CHECKING:
    from app.models.sequence_template import SequenceTemplate


class SequenceStep(TimestampedModel):
    __tablename__ = "sequence_steps"
    __table_args__ = (
        UniqueConstraint("template_id", "step_order", name="uq_step_template_order"),
    )

    template_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("sequence_templates.id"), nullable=False, index=True
    )
    step_order: Mapped[int] = mapped_column(Integer, nullable=False)
    # step_type: email | task (future)
    step_type: Mapped[str] = mapped_column(String, nullable=False, default="email")
    # delay_days: days to wait after the previous step (or enrollment) before this step is due
    delay_days: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    subject_template: Mapped[str | None] = mapped_column(String, nullable=True)
    body_template: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    template: Mapped["SequenceTemplate"] = relationship(
        "SequenceTemplate", back_populates="steps"
    )
