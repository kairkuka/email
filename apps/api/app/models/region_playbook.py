from sqlalchemy import Boolean, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base_model import TimestampedModel


class RegionPlaybook(TimestampedModel):
    __tablename__ = "region_playbooks"

    region_key: Mapped[str] = mapped_column(String, nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String, nullable=False)
    tone: Mapped[str | None] = mapped_column(String, nullable=True)
    opening_style: Mapped[str | None] = mapped_column(Text, nullable=True)
    # JSON array of strings — emphasis points for this region
    proof_points: Mapped[list | None] = mapped_column(JSON, nullable=True)
    cta_style: Mapped[str | None] = mapped_column(Text, nullable=True)
    objection_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    scoring_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
