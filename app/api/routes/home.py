from fastapi import APIRouter

router = APIRouter(tags=["Arch Sentinel"])


@router.get("/")
def home():
    return {"status": "ok", "service": "arch-sentinel"}