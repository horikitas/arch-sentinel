from pydantic import BaseModel
from typing import List, Literal, Optional


Severity = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]


class DesignFinding(BaseModel):
    severity: Severity
    category: str
    issue: str
    impact: str
    recommendation: str


class DesignReviewRequest(BaseModel):
    diagram_text: str
    context: Optional[str] = None
    review_depth: Literal["basic", "standard", "deep"] = "standard"


class DesignReviewResponse(BaseModel):
    agent: str = "design-agent"
    score: int
    summary: str
    findings: List[DesignFinding]
    recommendations: List[str]


class ArchitectureReviewResponse(BaseModel):
    overall_score: int
    summary: str
    findings: List[DesignFinding]
    recommendations: List[str]
    agent_results: dict[str, DesignReviewResponse]
    agents_run: List[str]