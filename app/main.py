import logging

import app.config  # noqa: F401 — load .env before agents initialize LLM clients

from fastapi import FastAPI
from app.api.routes.design_review import router as design_review_router
from app.api.routes.health_check import router as health_check_router
from app.api.routes.home import router as home_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)


app = FastAPI(title="Arch Sentinel")
app.include_router(home_router)
app.include_router(design_review_router)
app.include_router(health_check_router)