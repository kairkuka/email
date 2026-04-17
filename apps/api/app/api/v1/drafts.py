from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.v1.deps import Pagination, get_mail_service
from app.db.session import get_db
from app.models.draft import Draft
from app.models.lead import Lead
from app.schemas.common import Page
from app.schemas.draft import DraftCreate, DraftRead, DraftUpdate
from app.schemas.message import SendResponse
from app.services.mail_service import MailService, SendError

router = APIRouter()


def _get_or_404(db: Session, draft_id: str) -> Draft:
    draft = db.get(Draft, draft_id)
    if draft is None:
        raise HTTPException(status_code=404, detail="Draft not found")
    return draft


@router.post("", response_model=DraftRead, status_code=201)
def create_draft(body: DraftCreate, db: Session = Depends(get_db)) -> Draft:
    if db.get(Lead, body.lead_id) is None:
        raise HTTPException(
            status_code=422,
            detail=f"lead_id '{body.lead_id}' does not reference an existing lead.",
        )
    draft = Draft(**body.model_dump())
    db.add(draft)
    db.commit()
    db.refresh(draft)
    return draft


@router.get("", response_model=Page[DraftRead])
def list_drafts(
    lead_id: str | None = None,
    approval_status: str | None = None,
    pagination: Pagination = Depends(),
    db: Session = Depends(get_db),
) -> Page[DraftRead]:
    q = db.query(Draft)
    if lead_id is not None:
        q = q.filter(Draft.lead_id == lead_id)
    if approval_status is not None:
        q = q.filter(Draft.approval_status == approval_status)
    total: int = q.count()
    items = (
        q.order_by(Draft.created_at.desc())
        .offset(pagination.offset)
        .limit(pagination.limit)
        .all()
    )
    return Page(items=items, total=total, limit=pagination.limit, offset=pagination.offset)


@router.get("/{draft_id}", response_model=DraftRead)
def get_draft(draft_id: str, db: Session = Depends(get_db)) -> Draft:
    return _get_or_404(db, draft_id)


@router.patch("/{draft_id}", response_model=DraftRead)
def update_draft(
    draft_id: str,
    body: DraftUpdate,
    db: Session = Depends(get_db),
) -> Draft:
    draft = _get_or_404(db, draft_id)
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(draft, key, value)
    db.commit()
    db.refresh(draft)
    return draft


@router.post("/{draft_id}/send", response_model=SendResponse)
def send_draft(
    draft_id: str,
    svc: MailService = Depends(get_mail_service),
) -> SendResponse:
    try:
        result = svc.send_draft(draft_id)
    except SendError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    return SendResponse(
        message_id=result.message_id,
        lead_id=result.lead_id,
        provider=result.provider,
        provider_message_id=result.provider_message_id,
        provider_thread_id=result.provider_thread_id,
        sent_at=result.sent_at,
    )
