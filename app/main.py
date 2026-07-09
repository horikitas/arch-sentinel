import app.config  # noqa: F401 — load .env before agents initialize LLM clients

from fastapi import FastAPI
from app.api.routes.design_review import router as design_review_router


app = FastAPI(title="Arch Sentinel")
app.include_router(design_review_router)

@app.get("/")
def root():
    return {"message": "Arch Sentinel API"}

@app.get("/health")
def health_check():
    return {"status": "ok", "service": "arch-sentinel"}
