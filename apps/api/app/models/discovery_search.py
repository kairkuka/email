from typing import TYPE_CHECKING, List

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base_model import TimestampedModel

if TYPE_CHECKING:
    from app.models.discovery_result import DiscoveryResult


class DiscoverySearch(TimestampedModel):
    __tablename__ = "discovery_searches"

    # nullable FK — searches can be created before a campaign exists
    campaign_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    query_name: Mapped[str] = mapped_column(String, nullable=False)
    region: Mapped[str | None] = mapped_column(String, nullable=True)
    country: Mapped[str | None] = mapped_column(String, nullable=True)
    thesis: Mapped[str | None] = mapped_column(String, nullable=True)
    stage: Mapped[str | None] = mapped_column(String, nullable=True)
    # e.g. "mock" | "crunchbase" | "linkedin" — identifies which provider ran
    source_type: Mapped[str] = mapped_column(String, nullable=False, default="mock")
    # "pending" | "running" | "completed" | "failed"
    status: Mapped[str] = mapped_column(String, nullable=False, default="pending")
    result_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    results: Mapped[List["DiscoveryResult"]] = relationship(
        "DiscoveryResult", back_populates="search"
    )
