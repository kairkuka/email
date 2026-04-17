from fastapi import APIRouter

from app.api.v1.campaigns import router as campaigns_router
from app.api.v1.investors import router as investors_router
from app.api.v1.leads import router as leads_router

router = APIRouter()


@router.get("/health", tags=["health"])
def v1_health() -> dict:
    return {"status": "ok", "version": "v1"}


router.include_router(campaigns_router, prefix="/campaigns", tags=["campaigns"])
router.include_router(investors_router, prefix="/investors", tags=["investors"])
router.include_router(leads_router, prefix="/leads", tags=["leads"])
