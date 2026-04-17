from datetime import datetime
from typing import TYPE_CHECKING, List

from sqlalchemy import DateTime, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base_model import TimestampedModel

if TYPE_CHECKING:
    from app.models.campaign import Campaign
    from app.models.draft import Draft
    from app.models.investor import Investor
    from app.models.message import Message


class Lead(TimestampedModel):
    __tablename__ = "leads"

    campaign_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("campaigns.id"), nullable=False, index=True
    )
    investor_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("investors.id"), nullable=False, index=True
    )
    fit_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    fit_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    # status: new | contacted | replied | meeting | rejected | closed
    status: Mapped[str] = mapped_column(String, nullable=False, default="new")
    owner: Mapped[str | None] = mapped_column(String, nullable=True)
    last_contact_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    next_followup_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    campaign: Mapped["Campaign"] = relationship("Campaign", back_populates="leads")
    investor: Mapped["Investor"] = relationship("Investor", back_populates="leads")
    drafts: Mapped[List["Draft"]] = relationship("Draft", back_populates="lead")
    messages: Mapped[List["Message"]] = relationship("Message", back_populates="lead")
