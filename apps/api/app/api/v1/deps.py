from fastapi import Depends, Query
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.services.discovery_providers.base import DiscoveryProvider
from app.services.discovery_providers.mock_provider import MockDiscoveryProvider
from app.services.mail_providers.microsoft_graph import GraphMailProvider
from app.services.mail_service import MailService
from app.services.reply_classifier import ReplyClassifier
from app.services.reply_sync_service import ReplySyncService
from app.services.draft_generator import DraftGenerator
from app.services.lead_scoring_service import LeadScoringService
from app.services.region_scoring import RegionScoringHelper
from app.services.sequence_scheduler import SequenceScheduler


class Pagination:
    """Reusable query-param dependency for offset/limit pagination."""

    DEFAULT_LIMIT = 50
    MAX_LIMIT = 500

    def __init__(
        self,
        limit: int = Query(default=DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
        offset: int = Query(default=0, ge=0),
    ) -> None:
        self.limit = limit
        self.offset = offset


def get_mail_provider() -> GraphMailProvider:
    return GraphMailProvider(settings=get_settings())


def get_mail_service(
    db: Session = Depends(get_db),
    provider: GraphMailProvider = Depends(get_mail_provider),
) -> MailService:
    return MailService(db=db, provider=provider)


def get_reply_sync_service(
    db: Session = Depends(get_db),
    provider: GraphMailProvider = Depends(get_mail_provider),
) -> ReplySyncService:
    return ReplySyncService(db=db, provider=provider, classifier=ReplyClassifier())


def get_sequence_scheduler() -> SequenceScheduler:
    return SequenceScheduler()


def get_draft_generator() -> DraftGenerator:
    return DraftGenerator()


def get_discovery_provider() -> DiscoveryProvider:
    return MockDiscoveryProvider()


def get_region_scoring_helper() -> RegionScoringHelper:
    return RegionScoringHelper()


def get_lead_scoring_service(
    db: Session = Depends(get_db),
    scoring_helper: RegionScoringHelper = Depends(get_region_scoring_helper),
) -> LeadScoringService:
    return LeadScoringService(db=db, scoring_helper=scoring_helper)
