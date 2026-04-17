from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.v1.deps import Pagination
from app.db.session import get_db
from app.models.campaign import Campaign
from app.models.lead import Lead
from app.schemas.campaign import CampaignCreate, CampaignRead, CampaignUpdate
from app.schemas.common import Page

router = APIRouter()


def _get_or_404(db: Session, campaign_id: str) -> Campaign:
    campaign = db.get(Campaign, campaign_id)
    if campaign is None:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return campaign


@router.post("", response_model=CampaignRead, status_code=201)
def create_campaign(body: CampaignCreate, db: Session = Depends(get_db)) -> Campaign:
    campaign = Campaign(**body.model_dump())
    db.add(campaign)
    db.commit()
    db.refresh(campaign)
    return campaign


@router.get("", response_model=Page[CampaignRead])
def list_campaigns(
    status: str | None = Query(default=None),
    region: str | None = Query(default=None),
    country: str | None = Query(default=None),
    pagination: Pagination = Depends(),
    db: Session = Depends(get_db),
) -> Page[CampaignRead]:
    q = db.query(Campaign)
    if status is not None:
        q = q.filter(Campaign.status == status)
    if region is not None:
        q = q.filter(Campaign.region == region)
    if country is not None:
        q = q.filter(Campaign.country == country)

    total: int = q.count()
    items = (
        q.order_by(Campaign.created_at.desc())
        .offset(pagination.offset)
        .limit(pagination.limit)
        .all()
    )
    return Page(items=items, total=total, limit=pagination.limit, offset=pagination.offset)


@router.get("/{campaign_id}", response_model=CampaignRead)
def get_campaign(campaign_id: str, db: Session = Depends(get_db)) -> Campaign:
    return _get_or_404(db, campaign_id)


@router.patch("/{campaign_id}", response_model=CampaignRead)
def update_campaign(
    campaign_id: str,
    body: CampaignUpdate,
    db: Session = Depends(get_db),
) -> Campaign:
    campaign = _get_or_404(db, campaign_id)
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(campaign, key, value)
    db.commit()
    db.refresh(campaign)
    return campaign


@router.delete("/{campaign_id}", status_code=204)
def delete_campaign(campaign_id: str, db: Session = Depends(get_db)) -> None:
    campaign = _get_or_404(db, campaign_id)
    lead_count: int = db.query(Lead).filter(Lead.campaign_id == campaign_id).count()
    if lead_count > 0:
        raise HTTPException(
            status_code=409,
            detail=f"Cannot delete: campaign has {lead_count} dependent lead(s). Remove leads first.",
        )
    db.delete(campaign)
    db.commit()
