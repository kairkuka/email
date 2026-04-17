from typing import TYPE_CHECKING

from sqlalchemy import JSON, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base_model import TimestampedModel

if TYPE_CHECKING:
    from app.models.discovery_search import DiscoverySearch


class DiscoveryResult(TimestampedModel):
    __tablename__ = "discovery_results"

    search_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("discovery_searches.id"), nullable=False, index=True
    )
    # opaque ID from the external source, used for intra-search dedup
    external_id: Mapped[str | None] = mapped_column(String, nullable=True)

    # Mirrors Investor fields so the promote flow is a direct mapping
    investor_name: Mapped[str] = mapped_column(String, nullable=False)
    person_name: Mapped[str | None] = mapped_column(String, nullable=True)
    role: Mapped[str | None] = mapped_column(String, nullable=True)
    website: Mapped[str | None] = mapped_column(String, nullable=True)
    linkedin_url: Mapped[str | None] = mapped_column(String, nullable=True)
    country: Mapped[str | None] = mapped_column(String, nullable=True)
    region: Mapped[str | None] = mapped_column(String, nullable=True)
    stage_focus: Mapped[str | None] = mapped_column(String, nullable=True)
    thesis_tags: Mapped[list | None] = mapped_column(JSON, nullable=True)
    contact_email: Mapped[str | None] = mapped_column(String, nullable=True)
    contact_confidence: Mapped[str | None] = mapped_column(String, nullable=True)
    source: Mapped[str | None] = mapped_column(String, nullable=True)
    source_url: Mapped[str | None] = mapped_column(String, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    raw_payload_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # "new" | "shortlisted" | "rejected" | "promoted"
    review_status: Mapped[str] = mapped_column(String, nullable=False, default="new")

    search: Mapped["DiscoverySearch"] = relationship("DiscoverySearch", back_populates="results")
