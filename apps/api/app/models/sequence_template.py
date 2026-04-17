from typing import TYPE_CHECKING, List

from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base_model import TimestampedModel

if TYPE_CHECKING:
    from app.models.lead_sequence_state import LeadSequenceState
    from app.models.sequence_step import SequenceStep


class SequenceTemplate(TimestampedModel):
    __tablename__ = "sequence_templates"

    name: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    steps: Mapped[List["SequenceStep"]] = relationship(
        "SequenceStep", back_populates="template", order_by="SequenceStep.step_order"
    )
    enrollments: Mapped[List["LeadSequenceState"]] = relationship(
        "LeadSequenceState", back_populates="template"
    )
