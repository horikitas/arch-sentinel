import logging
from pathlib import Path

import app.config  # noqa: F401 — load .env before agents initialize LLM clients

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes.health_check import router as health_check_router
from app.api.routes.home import router as home_router
from app.api.routes.reivew_apis import router as review_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app = FastAPI(title="Arch Sentinel")
app.include_router(home_router, prefix="/api")
app.include_router(review_router)
app.include_router(health_check_router)
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/")
def ui():
    return FileResponse(FRONTEND_DIR / "index.html")
