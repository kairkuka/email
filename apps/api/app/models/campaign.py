from typing import TYPE_CHECKING, List

from sqlalchemy import Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base_model import TimestampedModel

if TYPE_CHECKING:
    from app.models.lead import Lead


class Campaign(TimestampedModel):
    __tablename__ = "campaigns"

    name: Mapped[str] = mapped_column(String, nullable=False)
    region: Mapped[str | None] = mapped_column(String, nullable=True)
    country: Mapped[str | None] = mapped_column(String, nullable=True)
    # stage / thesis describe what kind of investment this campaign targets
    stage: Mapped[str | None] = mapped_column(String, nullable=True)
    thesis: Mapped[str | None] = mapped_column(Text, nullable=True)
    # status: draft | active | paused | archived
    status: Mapped[str] = mapped_column(String, nullable=False, default="draft")
    send_cap_daily: Mapped[int] = mapped_column(Integer, nullable=False, default=10)

    leads: Mapped[List["Lead"]] = relationship("Lead", back_populates="campaign")
