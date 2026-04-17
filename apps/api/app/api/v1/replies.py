from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.v1.deps import Pagination
from app.db.session import get_db
from app.models.message import Message
from app.schemas.common import Page
from app.schemas.reply import LeadRef, NextActionSuggestion, ReplyDetailRead, ReplyRead
from app.services.reply_classifier import ReplyClassifier

router = APIRouter()

_classifier = ReplyClassifier()


def _to_detail(message: Message) -> ReplyDetailRead:
    lead_ref: LeadRef | None = None
    if message.lead is not None:
        lead_ref = LeadRef.model_validate(message.lead)

    next_action: NextActionSuggestion | None = None
    if message.classification:
        na = _classifier.next_action(message.classification)
        next_action = NextActionSuggestion(
            action_type=na.action_type,
            suggested_status=na.suggested_status,
            reason=na.reason,
        )

    return ReplyDetailRead(
        id=message.id,
        lead_id=message.lead_id,
        provider=message.provider,
        provider_message_id=message.provider_message_id,
        provider_thread_id=message.provider_thread_id,
        subject=message.subject,
        body_snapshot=message.body_snapshot,
        from_email=message.from_email,
        from_name=message.from_name,
        classification=message.classification,
        sent_at=message.sent_at,
        created_at=message.created_at,
        updated_at=message.updated_at,
        lead=lead_ref,
        next_action=next_action,
    )


@router.get("", response_model=Page[ReplyRead])
def list_replies(
    lead_id: str | None = None,
    classification: str | None = None,
    matched: bool | None = None,
    pagination: Pagination = Depends(),
    db: Session = Depends(get_db),
) -> Page[ReplyRead]:
    q = db.query(Message).filter(Message.direction == "inbound")

    if lead_id is not None:
        q = q.filter(Message.lead_id == lead_id)
    if classification is not None:
        q = q.filter(Message.classification == classification)
    if matched is True:
        q = q.filter(Message.lead_id.isnot(None))
    elif matched is False:
        q = q.filter(Message.lead_id.is_(None))

    total: int = q.count()
    items = (
        q.order_by(Message.created_at.desc())
        .offset(pagination.offset)
        .limit(pagination.limit)
        .all()
    )
    return Page(items=items, total=total, limit=pagination.limit, offset=pagination.offset)


@router.get("/{message_id}", response_model=ReplyDetailRead)
def get_reply(message_id: str, db: Session = Depends(get_db)) -> ReplyDetailRead:
    message = db.get(Message, message_id)
    if message is None or message.direction != "inbound":
        raise HTTPException(status_code=404, detail="Reply not found")
    return _to_detail(message)
