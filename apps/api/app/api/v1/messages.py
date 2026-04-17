from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.v1.deps import Pagination
from app.db.session import get_db
from app.models.message import Message
from app.schemas.common import Page
from app.schemas.message import MessageRead

router = APIRouter()


@router.get("", response_model=Page[MessageRead])
def list_messages(
    lead_id: str | None = None,
    pagination: Pagination = Depends(),
    db: Session = Depends(get_db),
) -> Page[MessageRead]:
    q = db.query(Message)
    if lead_id is not None:
        q = q.filter(Message.lead_id == lead_id)
    total: int = q.count()
    items = (
        q.order_by(Message.created_at.desc())
        .offset(pagination.offset)
        .limit(pagination.limit)
        .all()
    )
    return Page(items=items, total=total, limit=pagination.limit, offset=pagination.offset)


@router.get("/{message_id}", response_model=MessageRead)
def get_message(message_id: str, db: Session = Depends(get_db)) -> Message:
    message = db.get(Message, message_id)
    if message is None:
        raise HTTPException(status_code=404, detail="Message not found")
    return message
