from fastapi import APIRouter

router = APIRouter(prefix="/api/v1", tags=["Arch Sentinel"])


@router.get("/")
def home():
    return {"status": "ok", "service": "arch-sentinel"}