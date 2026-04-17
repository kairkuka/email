from fastapi import APIRouter

from app.api.v1.campaigns import router as campaigns_router
from app.api.v1.discovery import router as discovery_router
from app.api.v1.drafts import router as drafts_router
from app.api.v1.investors import router as investors_router
from app.api.v1.lead_sequences import router as lead_sequences_router
from app.api.v1.leads import router as leads_router
from app.api.v1.mail import router as mail_router
from app.api.v1.messages import router as messages_router
from app.api.v1.region_playbooks import router as region_playbooks_router
from app.api.v1.replies import router as replies_router
from app.api.v1.sequence_steps import router as sequence_steps_router
from app.api.v1.sequences import router as sequences_router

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
router.include_router(sequences_router, prefix="/sequences", tags=["sequences"])
router.include_router(sequence_steps_router, prefix="/sequence-steps", tags=["sequence-steps"])
router.include_router(lead_sequences_router, tags=["lead-sequences"])
router.include_router(
    region_playbooks_router, prefix="/region-playbooks", tags=["region-playbooks"]
)
router.include_router(discovery_router, prefix="/discovery", tags=["discovery"])
