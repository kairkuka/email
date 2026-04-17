from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.v1.deps import Pagination, get_db, get_discovery_provider_registry
from app.models.discovery_result import DiscoveryResult
from app.models.discovery_search import DiscoverySearch
from app.schemas.common import Page
from app.schemas.discovery import (
    BulkPromoteRequest,
    BulkPromoteResponse,
    DiscoveryPromoteResponse,
    DiscoveryResultRead,
    DiscoveryResultUpdate,
    DiscoveryRunResponse,
    DiscoverySearchCreate,
    DiscoverySearchRead,
    DiscoverySourceInfo,
)
from app.services.discovery_providers.registry import ProviderRegistry
from app.services.discovery_service import DiscoveryService

router = APIRouter()


def _get_svc(
    db: Session = Depends(get_db),
    registry: ProviderRegistry = Depends(get_discovery_provider_registry),
) -> DiscoveryService:
    return DiscoveryService(db=db, registry=registry)


def _search_or_404(db: Session, search_id: str) -> DiscoverySearch:
    search = db.get(DiscoverySearch, search_id)
    if search is None:
        raise HTTPException(status_code=404, detail="DiscoverySearch not found")
    return search


def _result_or_404(db: Session, result_id: str) -> DiscoveryResult:
    result = db.get(DiscoveryResult, result_id)
    if result is None:
        raise HTTPException(status_code=404, detail="DiscoveryResult not found")
    return result


# ------------------------------------------------------------------
# Sources (literal path — must come before parameterized routes)
# ------------------------------------------------------------------


@router.get("/sources", response_model=list[DiscoverySourceInfo])
def list_sources(
    registry: ProviderRegistry = Depends(get_discovery_provider_registry),
) -> list[dict]:
    return registry.source_info()


# ------------------------------------------------------------------
# Searches
# ------------------------------------------------------------------


@router.post("/searches", response_model=DiscoverySearchRead, status_code=201)
def create_search(
    body: DiscoverySearchCreate,
    svc: DiscoveryService = Depends(_get_svc),
) -> DiscoverySearch:
    try:
        return svc.create_search(body)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/searches", response_model=Page[DiscoverySearchRead])
def list_searches(
    campaign_id: str | None = Query(default=None),
    status: str | None = Query(default=None),
    pagination: Pagination = Depends(),
    db: Session = Depends(get_db),
) -> Page[DiscoverySearchRead]:
    q = db.query(DiscoverySearch)
    if campaign_id is not None:
        q = q.filter(DiscoverySearch.campaign_id == campaign_id)
    if status is not None:
        q = q.filter(DiscoverySearch.status == status)

    total = q.count()
    items = (
        q.order_by(DiscoverySearch.created_at.desc())
        .offset(pagination.offset)
        .limit(pagination.limit)
        .all()
    )
    return Page(items=items, total=total, limit=pagination.limit, offset=pagination.offset)


@router.get("/searches/{search_id}", response_model=DiscoverySearchRead)
def get_search(search_id: str, db: Session = Depends(get_db)) -> DiscoverySearch:
    return _search_or_404(db, search_id)


@router.post("/searches/{search_id}/run", response_model=DiscoveryRunResponse)
def run_search(
    search_id: str,
    svc: DiscoveryService = Depends(_get_svc),
) -> DiscoveryRunResponse:
    _search_or_404(svc._db, search_id)  # 404 guard
    try:
        return svc.run_search(search_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/searches/{search_id}/results", response_model=Page[DiscoveryResultRead])
def list_results(
    search_id: str,
    review_status: str | None = Query(default=None),
    country: str | None = Query(default=None),
    region: str | None = Query(default=None),
    pagination: Pagination = Depends(),
    db: Session = Depends(get_db),
) -> Page[DiscoveryResultRead]:
    _search_or_404(db, search_id)

    q = db.query(DiscoveryResult).filter(DiscoveryResult.search_id == search_id)
    if review_status is not None:
        q = q.filter(DiscoveryResult.review_status == review_status)
    if country is not None:
        q = q.filter(DiscoveryResult.country == country)
    if region is not None:
        q = q.filter(DiscoveryResult.region == region)

    total = q.count()
    items = (
        q.order_by(DiscoveryResult.created_at.asc())
        .offset(pagination.offset)
        .limit(pagination.limit)
        .all()
    )
    return Page(items=items, total=total, limit=pagination.limit, offset=pagination.offset)


@router.post(
    "/searches/{search_id}/promote-selected",
    response_model=BulkPromoteResponse,
)
def promote_selected(
    search_id: str,
    body: BulkPromoteRequest,
    svc: DiscoveryService = Depends(_get_svc),
) -> BulkPromoteResponse:
    _search_or_404(svc._db, search_id)

    results: list[DiscoveryPromoteResponse] = []
    promoted = 0
    skipped = 0

    for result_id in body.result_ids:
        result = svc._db.get(DiscoveryResult, result_id)
        if result is None or result.search_id != search_id:
            skipped += 1
            continue
        try:
            outcome = svc.promote_result(result_id)
            results.append(outcome)
            promoted += 1
        except Exception:  # noqa: BLE001
            skipped += 1

    return BulkPromoteResponse(
        requested=len(body.result_ids),
        promoted=promoted,
        skipped=skipped,
        results=results,
    )


# ------------------------------------------------------------------
# Results
# ------------------------------------------------------------------


@router.patch("/results/{result_id}", response_model=DiscoveryResultRead)
def update_result(
    result_id: str,
    body: DiscoveryResultUpdate,
    svc: DiscoveryService = Depends(_get_svc),
) -> DiscoveryResult:
    try:
        return svc.update_result_review(
            result_id=result_id,
            review_status=body.review_status,
            notes=body.notes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/results/{result_id}/promote", response_model=DiscoveryPromoteResponse)
def promote_result(
    result_id: str,
    svc: DiscoveryService = Depends(_get_svc),
) -> DiscoveryPromoteResponse:
    try:
        return svc.promote_result(result_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
