from fastapi import APIRouter, Depends, HTTPException

from app.api.v1.deps import get_reply_sync_service
from app.schemas.reply import ReplySyncResponse
from app.services.mail_providers.base import ProviderError
from app.services.reply_sync_service import ReplySyncService

router = APIRouter()


@router.post("/sync-replies", response_model=ReplySyncResponse)
def sync_replies(
    max_results: int = 50,
    svc: ReplySyncService = Depends(get_reply_sync_service),
) -> ReplySyncResponse:
    """
    Fetch recent inbound messages from the configured mailbox, match them to
    existing Leads, persist new inbound Message rows, classify replies, and
    update Lead status.  Idempotent — already-synced messages are skipped.
    """
    try:
        result = svc.sync(max_results=max_results)
    except ProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return ReplySyncResponse(
        fetched_count=result.fetched_count,
        matched_count=result.matched_count,
        unmatched_count=result.unmatched_count,
        created_count=result.created_count,
    )
