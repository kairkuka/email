from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, selectinload

from app.api.v1.deps import (
    Pagination,
    get_db,
    get_draft_generator,
    get_lead_scoring_service,
)
from app.models.campaign import Campaign
from app.models.draft import Draft
from app.models.event_log import EventLog
from app.models.investor import Investor
from app.models.lead import Lead
from app.models.lead_sequence_state import LeadSequenceState
from app.models.message import Message
from app.schemas.common import Page
from app.schemas.draft import DraftRead
from app.schemas.lead import (
    LeadCreate,
    LeadDetailRead,
    LeadRead,
    LeadUpdate,
    ScoreBatchRequest,
    ScoreBatchResponse,
)
from app.schemas.region_playbook import PreviewDraftResponse
from app.schemas.reply import NextActionSuggestion
from app.services.draft_generator import DraftGenerator
from app.services.lead_scoring_service import LeadScoringService
from app.services.reply_classifier import ReplyClassifier

router = APIRouter()

_EAGER = [selectinload(Lead.campaign), selectinload(Lead.investor)]
_classifier = ReplyClassifier()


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


# ------------------------------------------------------------------
# Collection endpoints
# ------------------------------------------------------------------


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


@router.post("/score-batch", response_model=ScoreBatchResponse)
def score_batch(
    body: ScoreBatchRequest,
    svc: LeadScoringService = Depends(get_lead_scoring_service),
) -> ScoreBatchResponse:
    result = svc.score_batch(body.lead_ids)
    return ScoreBatchResponse(
        requested_count=result.requested_count,
        updated_count=result.updated_count,
        skipped_count=result.skipped_count,
    )


# ------------------------------------------------------------------
# Item endpoints
# ------------------------------------------------------------------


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


@router.post("/{lead_id}/score", response_model=LeadRead)
def score_lead(
    lead_id: str,
    svc: LeadScoringService = Depends(get_lead_scoring_service),
) -> Lead:
    try:
        return svc.score_lead(lead_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{lead_id}/generate-draft", response_model=DraftRead, status_code=201)
def generate_draft(
    lead_id: str,
    db: Session = Depends(get_db),
    generator: DraftGenerator = Depends(get_draft_generator),
) -> Draft:
    """
    Generate a pending draft for a lead using the region playbook from its campaign.

    V1 rule: multiple pending drafts are allowed for the same lead. The caller
    decides which one to approve and send.
    """
    _get_or_404(db, lead_id)  # 404 guard

    try:
        result = generator.generate(db, lead_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    draft = Draft(
        lead_id=lead_id,
        subject=result.subject,
        body=result.body,
        variant="initial_outreach",
        approval_status="pending",
    )
    db.add(draft)
    db.flush()
    db.add(
        EventLog(
            entity_type="draft",
            entity_id=draft.id,
            action="draft.generated",
            payload_json={
                "lead_id": lead_id,
                "region_key": result.region_key,
                "playbook_id": result.playbook_id,
            },
        )
    )
    db.commit()
    db.refresh(draft)
    return draft


@router.get("/{lead_id}/draft-preview", response_model=PreviewDraftResponse)
def draft_preview(
    lead_id: str,
    db: Session = Depends(get_db),
    generator: DraftGenerator = Depends(get_draft_generator),
) -> PreviewDraftResponse:
    """Generate a draft preview without persisting a Draft row."""
    _get_or_404(db, lead_id)  # 404 guard

    try:
        result = generator.generate(db, lead_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    db.add(
        EventLog(
            entity_type="lead",
            entity_id=lead_id,
            action="lead.draft_preview_generated",
            payload_json={
                "region_key": result.region_key,
                "playbook_id": result.playbook_id,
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


@router.get("/{lead_id}/detail", response_model=LeadDetailRead)
def get_lead_detail(lead_id: str, db: Session = Depends(get_db)) -> LeadDetailRead:
    """Extended lead read with counts, region key, and latest next-action suggestion."""
    lead = _get_or_404(db, lead_id)

    region_key: str | None = lead.campaign.region if lead.campaign else None

    draft_count: int = db.query(Draft).filter(Draft.lead_id == lead_id).count()
    outbound_count: int = (
        db.query(Message)
        .filter(Message.lead_id == lead_id, Message.direction == "outbound")
        .count()
    )
    inbound_count: int = (
        db.query(Message)
        .filter(Message.lead_id == lead_id, Message.direction == "inbound")
        .count()
    )

    active_state = (
        db.query(LeadSequenceState)
        .filter(LeadSequenceState.lead_id == lead_id, LeadSequenceState.status == "active")
        .first()
    )

    latest_reply = (
        db.query(Message)
        .filter(
            Message.lead_id == lead_id,
            Message.direction == "inbound",
            Message.classification.isnot(None),
        )
        .order_by(Message.created_at.desc())
        .first()
    )

    latest_next_action: NextActionSuggestion | None = None
    if latest_reply and latest_reply.classification:
        na = _classifier.next_action(latest_reply.classification)
        latest_next_action = NextActionSuggestion(
            action_type=na.action_type,
            suggested_status=na.suggested_status,
            reason=na.reason,
        )

    return LeadDetailRead(
        id=lead.id,
        campaign_id=lead.campaign_id,
        investor_id=lead.investor_id,
        fit_score=lead.fit_score,
        fit_reason=lead.fit_reason,
        status=lead.status,
        owner=lead.owner,
        last_contact_at=lead.last_contact_at,
        next_followup_at=lead.next_followup_at,
        created_at=lead.created_at,
        updated_at=lead.updated_at,
        campaign=lead.campaign,
        investor=lead.investor,
        region_key=region_key,
        draft_count=draft_count,
        outbound_count=outbound_count,
        inbound_count=inbound_count,
        active_sequence_state_id=active_state.id if active_state else None,
        latest_next_action=latest_next_action,
    )
