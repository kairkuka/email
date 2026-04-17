from fastapi import APIRouter

router = APIRouter()


@router.get("/health", tags=["health"])
def v1_health() -> dict:
    return {"status": "ok", "version": "v1"}
