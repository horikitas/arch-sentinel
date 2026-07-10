from fastapi import APIRouter
from app.models.design_review import (
    ArchitectureReviewResponse,
    DesignReviewRequest,
    DesignReviewResponse,
)
from app.agents.design_agent import DesignAgent
from app.agents.orchestrator import ReviewOrchestrator

design_agent = DesignAgent()
orchestrator = ReviewOrchestrator()
router = APIRouter(prefix="/api/v1/reviews", tags=["Design Review"])


@router.get("/")
def test():
    return {"message": "Design review works"}


@router.post("/design", response_model=DesignReviewResponse)
def review_design(request: DesignReviewRequest):
    return design_agent.review(request)


@router.post("/full", response_model=ArchitectureReviewResponse)
def review_architecture(request: DesignReviewRequest):
    return orchestrator.review(request)