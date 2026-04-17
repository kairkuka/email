from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.v1.deps import Pagination
from app.db.session import get_db
from app.models.investor import Investor
from app.models.lead import Lead
from app.schemas.common import Page
from app.schemas.intake import InvestorImportRequest, InvestorImportSummary
from app.schemas.investor import InvestorCreate, InvestorRead, InvestorUpdate
from app.services.investor_intake_service import InvestorIntakeService

router = APIRouter()


def _get_or_404(db: Session, investor_id: str) -> Investor:
    investor = db.get(Investor, investor_id)
    if investor is None:
        raise HTTPException(status_code=404, detail="Investor not found")
    return investor


@router.post("", response_model=InvestorRead, status_code=201)
def create_investor(body: InvestorCreate, db: Session = Depends(get_db)) -> Investor:
    investor = Investor(**body.model_dump())
    db.add(investor)
    db.commit()
    db.refresh(investor)
    return investor


@router.get("", response_model=Page[InvestorRead])
def list_investors(
    country: str | None = Query(default=None),
    region: str | None = Query(default=None),
    source: str | None = Query(default=None),
    contact_confidence: str | None = Query(default=None),
    investor_name: str | None = Query(default=None, description="Partial name search"),
    person_name: str | None = Query(default=None, description="Partial name search"),
    pagination: Pagination = Depends(),
    db: Session = Depends(get_db),
) -> Page[InvestorRead]:
    q = db.query(Investor)

    if country is not None:
        q = q.filter(Investor.country == country)
    if region is not None:
        q = q.filter(Investor.region == region)
    if source is not None:
        q = q.filter(Investor.source == source)
    if contact_confidence is not None:
        q = q.filter(Investor.contact_confidence == contact_confidence)
    if investor_name is not None:
        q = q.filter(Investor.investor_name.ilike(f"%{investor_name}%"))
    if person_name is not None:
        q = q.filter(Investor.person_name.ilike(f"%{person_name}%"))

    total: int = q.count()
    items = (
        q.order_by(Investor.created_at.desc())
        .offset(pagination.offset)
        .limit(pagination.limit)
        .all()
    )
    return Page(items=items, total=total, limit=pagination.limit, offset=pagination.offset)


@router.post("/import", response_model=InvestorImportSummary, status_code=200)
def import_investors(
    body: InvestorImportRequest,
    db: Session = Depends(get_db),
) -> InvestorImportSummary:
    svc = InvestorIntakeService(db=db)
    return svc.process_import(body)


@router.get("/{investor_id}", response_model=InvestorRead)
def get_investor(investor_id: str, db: Session = Depends(get_db)) -> Investor:
    return _get_or_404(db, investor_id)


@router.patch("/{investor_id}", response_model=InvestorRead)
def update_investor(
    investor_id: str,
    body: InvestorUpdate,
    db: Session = Depends(get_db),
) -> Investor:
    investor = _get_or_404(db, investor_id)
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(investor, key, value)
    db.commit()
    db.refresh(investor)
    return investor


@router.delete("/{investor_id}", status_code=204)
def delete_investor(investor_id: str, db: Session = Depends(get_db)) -> None:
    investor = _get_or_404(db, investor_id)
    lead_count: int = db.query(Lead).filter(Lead.investor_id == investor_id).count()
    if lead_count > 0:
        raise HTTPException(
            status_code=409,
            detail=f"Cannot delete: investor has {lead_count} dependent lead(s). Remove leads first.",
        )
    db.delete(investor)
    db.commit()
