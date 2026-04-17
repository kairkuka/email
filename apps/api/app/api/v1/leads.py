from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, selectinload

from app.api.v1.deps import Pagination
from app.db.session import get_db
from app.models.campaign import Campaign
from app.models.draft import Draft
from app.models.investor import Investor
from app.models.lead import Lead
from app.models.message import Message
from app.schemas.common import Page
from app.schemas.lead import LeadCreate, LeadRead, LeadUpdate

router = APIRouter()

_EAGER = [selectinload(Lead.campaign), selectinload(Lead.investor)]


def _get_or_404(db: Session, lead_id: str) -> Lead:
    lead = (
        db.query(Lead)
        .options(*_EAGER)
        .filter(Lead.id == lead_id)
        .first()
    )
    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")
    return lead


@router.post("", response_model=LeadRead, status_code=201)
def create_lead(body: LeadCreate, db: Session = Depends(get_db)) -> Lead:
    if db.get(Campaign, body.campaign_id) is None:
        raise HTTPException(
            status_code=422,
            detail=f"campaign_id '{body.campaign_id}' does not reference an existing campaign.",
        )
    if db.get(Investor, body.investor_id) is None:
        raise HTTPException(
            status_code=422,
            detail=f"investor_id '{body.investor_id}' does not reference an existing investor.",
        )

    lead = Lead(**body.model_dump())
    db.add(lead)
    db.commit()

    # Reload with relationships so the response includes campaign/investor refs.
    db.refresh(lead)
    return _get_or_404(db, lead.id)


@router.get("", response_model=Page[LeadRead])
def list_leads(
    campaign_id: str | None = Query(default=None),
    investor_id: str | None = Query(default=None),
    status: str | None = Query(default=None),
    owner: str | None = Query(default=None),
    pagination: Pagination = Depends(),
    db: Session = Depends(get_db),
) -> Page[LeadRead]:
    q = db.query(Lead).options(*_EAGER)

    if campaign_id is not None:
        q = q.filter(Lead.campaign_id == campaign_id)
    if investor_id is not None:
        q = q.filter(Lead.investor_id == investor_id)
    if status is not None:
        q = q.filter(Lead.status == status)
    if owner is not None:
        q = q.filter(Lead.owner == owner)

    total: int = q.count()
    items = (
        q.order_by(Lead.created_at.desc())
        .offset(pagination.offset)
        .limit(pagination.limit)
        .all()
    )
    return Page(items=items, total=total, limit=pagination.limit, offset=pagination.offset)


@router.get("/{lead_id}", response_model=LeadRead)
def get_lead(lead_id: str, db: Session = Depends(get_db)) -> Lead:
    return _get_or_404(db, lead_id)


@router.patch("/{lead_id}", response_model=LeadRead)
def update_lead(
    lead_id: str,
    body: LeadUpdate,
    db: Session = Depends(get_db),
) -> Lead:
    lead = _get_or_404(db, lead_id)
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(lead, key, value)
    db.commit()
    return _get_or_404(db, lead_id)


@router.delete("/{lead_id}", status_code=204)
def delete_lead(lead_id: str, db: Session = Depends(get_db)) -> None:
    lead = db.get(Lead, lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")

    child_count: int = (
        db.query(Draft).filter(Draft.lead_id == lead_id).count()
        + db.query(Message).filter(Message.lead_id == lead_id).count()
    )
    if child_count > 0:
        raise HTTPException(
            status_code=409,
            detail=f"Cannot delete: lead has {child_count} dependent draft(s)/message(s). Remove them first.",
        )
    db.delete(lead)
    db.commit()
