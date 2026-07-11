from fastapi import APIRouter

from app.agents.cost_agent import CostAgent
from app.agents.design_agent import DesignAgent
from app.agents.orchestrator import ReviewOrchestrator
from app.agents.security_agent import SecurityAgent
from app.models.design_review import (
    ArchitectureReviewResponse,
    DesignReviewRequest,
    DesignReviewResponse,
)
from app.services.review_prep import prepare_or_reject, to_agent_request

design_agent = DesignAgent()
cost_agent = CostAgent()
security_agent = SecurityAgent()
orchestrator = ReviewOrchestrator()
router = APIRouter(prefix="/api/v1/reviews", tags=["Design Review"])


@router.get("/")
def test():
    return {"message": "Design review works"}


@router.post("/design", response_model=DesignReviewResponse)
def review_design(request: DesignReviewRequest):
    prepared = prepare_or_reject(request)
    return design_agent.review(to_agent_request(prepared))


@router.post("/cost", response_model=DesignReviewResponse)
def review_cost(request: DesignReviewRequest):
    prepared = prepare_or_reject(request)
    return cost_agent.review(to_agent_request(prepared))


@router.post("/security", response_model=DesignReviewResponse)
def review_security(request: DesignReviewRequest):
    prepared = prepare_or_reject(request)
    return security_agent.review(to_agent_request(prepared))


@router.post("/full", response_model=ArchitectureReviewResponse)
def review_architecture(request: DesignReviewRequest):
    prepared = prepare_or_reject(request)
    return orchestrator.review(to_agent_request(prepared), prepared=prepared)
