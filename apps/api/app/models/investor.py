from typing import TYPE_CHECKING, List

from sqlalchemy import JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base_model import TimestampedModel

if TYPE_CHECKING:
    from app.models.lead import Lead


class Investor(TimestampedModel):
    __tablename__ = "investors"

    investor_name: Mapped[str] = mapped_column(String, nullable=False)
    person_name: Mapped[str | None] = mapped_column(String, nullable=True)
    role: Mapped[str | None] = mapped_column(String, nullable=True)
    website: Mapped[str | None] = mapped_column(String, nullable=True)
    linkedin_url: Mapped[str | None] = mapped_column(String, nullable=True)
    country: Mapped[str | None] = mapped_column(String, nullable=True)
    region: Mapped[str | None] = mapped_column(String, nullable=True)
    stage_focus: Mapped[str | None] = mapped_column(String, nullable=True)
    # JSON array of strings, e.g. ["b2b-saas", "fintech"]
    thesis_tags: Mapped[list | None] = mapped_column(JSON, nullable=True)
    contact_email: Mapped[str | None] = mapped_column(String, nullable=True)
    # contact_confidence: high | medium | low | unknown
    contact_confidence: Mapped[str | None] = mapped_column(String, nullable=True)
    source: Mapped[str | None] = mapped_column(String, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    leads: Mapped[List["Lead"]] = relationship("Lead", back_populates="investor")
