from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.v1.deps import Pagination, get_db
from app.models.event_log import EventLog
from app.models.region_playbook import RegionPlaybook
from app.schemas.common import Page
from app.schemas.region_playbook import (
    SUPPORTED_REGION_KEYS,
    PreviewDraftRequest,
    PreviewDraftResponse,
    RegionPlaybookCreate,
    RegionPlaybookRead,
    RegionPlaybookUpdate,
)
from app.services.draft_generator import DraftGenerator
from app.services.region_scoring import RegionScoringHelper

router = APIRouter()

_generator = DraftGenerator()
_scoring = RegionScoringHelper()


def _get_or_404(db: Session, playbook_id: str) -> RegionPlaybook:
    pb = db.get(RegionPlaybook, playbook_id)
    if pb is None:
        raise HTTPException(status_code=404, detail="Region playbook not found")
    return pb


def _check_one_active(db: Session, region_key: str, exclude_id: str | None = None) -> None:
    """Raise 409 if another active playbook already exists for this region."""
    q = db.query(RegionPlaybook).filter(
        RegionPlaybook.region_key == region_key,
        RegionPlaybook.is_active.is_(True),
    )
    if exclude_id:
        q = q.filter(RegionPlaybook.id != exclude_id)
    if q.first():
        raise HTTPException(
            status_code=409,
            detail=f"An active playbook for region '{region_key}' already exists. "
            "Deactivate it before creating another.",
        )


# ------------------------------------------------------------------
# Collection endpoints
# ------------------------------------------------------------------


@router.post("", response_model=RegionPlaybookRead, status_code=201)
def create_playbook(
    body: RegionPlaybookCreate,
    db: Session = Depends(get_db),
) -> RegionPlaybook:
    if body.is_active:
        _check_one_active(db, body.region_key)
    pb = RegionPlaybook(**body.model_dump())
    db.add(pb)
    db.flush()
    db.add(
        EventLog(
            entity_type="region_playbook",
            entity_id=pb.id,
            action="region_playbook.created",
            payload_json={"region_key": pb.region_key, "display_name": pb.display_name},
        )
    )
    db.commit()
    db.refresh(pb)
    return pb


@router.get("", response_model=Page[RegionPlaybookRead])
def list_playbooks(
    region_key: str | None = None,
    is_active: bool | None = None,
    pagination: Pagination = Depends(),
    db: Session = Depends(get_db),
) -> Page[RegionPlaybookRead]:
    q = db.query(RegionPlaybook)
    if region_key is not None:
        q = q.filter(RegionPlaybook.region_key == region_key)
    if is_active is not None:
        q = q.filter(RegionPlaybook.is_active.is_(is_active))
    total: int = q.count()
    items = (
        q.order_by(RegionPlaybook.display_name.asc())
        .offset(pagination.offset)
        .limit(pagination.limit)
        .all()
    )
    return Page(items=items, total=total, limit=pagination.limit, offset=pagination.offset)


# ------------------------------------------------------------------
# Named sub-resource endpoints (must be defined before /{playbook_id})
# ------------------------------------------------------------------


@router.get("/by-key/{region_key}", response_model=RegionPlaybookRead)
def get_playbook_by_key(region_key: str, db: Session = Depends(get_db)) -> RegionPlaybook:
    if region_key not in SUPPORTED_REGION_KEYS:
        raise HTTPException(
            status_code=422,
            detail=f"region_key must be one of: {sorted(SUPPORTED_REGION_KEYS)}",
        )
    pb = (
        db.query(RegionPlaybook)
        .filter(
            RegionPlaybook.region_key == region_key,
            RegionPlaybook.is_active.is_(True),
        )
        .first()
    )
    if pb is None:
        raise HTTPException(
            status_code=404,
            detail=f"No active playbook found for region '{region_key}'",
        )
    return pb


@router.post("/preview-draft", response_model=PreviewDraftResponse)
def preview_draft(
    body: PreviewDraftRequest,
    db: Session = Depends(get_db),
) -> PreviewDraftResponse:
    if body.region_key not in SUPPORTED_REGION_KEYS:
        raise HTTPException(
            status_code=422,
            detail=f"region_key must be one of: {sorted(SUPPORTED_REGION_KEYS)}",
        )

    # Resolve context: lead_id takes priority over inline fields
    if body.lead_id:
        result = _generator.generate(db, body.lead_id)
    else:
        playbook = _generator.get_playbook_for_region(db, body.region_key)
        result = _generator.generate_from_playbook(
            playbook,
            campaign_name=body.campaign_name or "",
            investor_name=body.investor_name or "",
            person_name=body.person_name,
            region_key=body.region_key,
        )

    if result.playbook_id:
        db.add(
            EventLog(
                entity_type="draft",
                entity_id=result.playbook_id,
                action="draft.region_playbook_applied",
                payload_json={
                    "region_key": result.region_key,
                    "playbook_id": result.playbook_id,
                    "preview": True,
                },
            )
        )
        db.commit()

    return PreviewDraftResponse(
        subject=result.subject,
        body=result.body,
        region_key=result.region_key,
        playbook_id=result.playbook_id,
        playbook_display_name=result.playbook_display_name,
        tone=result.tone,
        opening_style=result.opening_style,
        cta_style=result.cta_style,
    )


# ------------------------------------------------------------------
# Item endpoints
# ------------------------------------------------------------------


@router.get("/{playbook_id}", response_model=RegionPlaybookRead)
def get_playbook(playbook_id: str, db: Session = Depends(get_db)) -> RegionPlaybook:
    return _get_or_404(db, playbook_id)


@router.patch("/{playbook_id}", response_model=RegionPlaybookRead)
def update_playbook(
    playbook_id: str,
    body: RegionPlaybookUpdate,
    db: Session = Depends(get_db),
) -> RegionPlaybook:
    pb = _get_or_404(db, playbook_id)
    updates = body.model_dump(exclude_unset=True)

    # If activating, ensure no other active playbook exists for same region
    if updates.get("is_active") is True and not pb.is_active:
        _check_one_active(db, pb.region_key, exclude_id=pb.id)

    for key, value in updates.items():
        setattr(pb, key, value)

    db.add(
        EventLog(
            entity_type="region_playbook",
            entity_id=pb.id,
            action="region_playbook.updated",
            payload_json={"region_key": pb.region_key, "fields": list(updates.keys())},
        )
    )
    db.commit()
    db.refresh(pb)
    return pb


@router.delete("/{playbook_id}", status_code=204)
def delete_playbook(playbook_id: str, db: Session = Depends(get_db)) -> None:
    pb = _get_or_404(db, playbook_id)
    db.add(
        EventLog(
            entity_type="region_playbook",
            entity_id=pb.id,
            action="region_playbook.deleted",
            payload_json={"region_key": pb.region_key, "display_name": pb.display_name},
        )
    )
    db.delete(pb)
    db.commit()
