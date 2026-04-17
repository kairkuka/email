from fastapi import APIRouter

from app.api.v1.campaigns import router as campaigns_router
from app.api.v1.drafts import router as drafts_router
from app.api.v1.investors import router as investors_router
from app.api.v1.leads import router as leads_router
from app.api.v1.mail import router as mail_router
from app.api.v1.messages import router as messages_router
from app.api.v1.replies import router as replies_router

router = APIRouter()


@router.get("/health", tags=["health"])
def v1_health() -> dict:
    return {"status": "ok", "version": "v1"}


router.include_router(campaigns_router, prefix="/campaigns", tags=["campaigns"])
router.include_router(investors_router, prefix="/investors", tags=["investors"])
router.include_router(leads_router, prefix="/leads", tags=["leads"])
router.include_router(drafts_router, prefix="/drafts", tags=["drafts"])
router.include_router(messages_router, prefix="/messages", tags=["messages"])
router.include_router(mail_router, prefix="/mail", tags=["mail"])
router.include_router(replies_router, prefix="/replies", tags=["replies"])
