from pydantic import BaseModel, model_validator
from typing import List, Literal, Optional

from app.models.validation import DiagramValidationResult


Severity = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]


class DesignFinding(BaseModel):
    severity: Severity
    category: str
    issue: str
    impact: str
    recommendation: str


class DesignReviewRequest(BaseModel):
    """Accept either diagram text, a base64 image, or both."""

    diagram_text: Optional[str] = None
    diagram_image_base64: Optional[str] = None
    diagram_image_media_type: str = "image/png"
    context: Optional[str] = None
    review_depth: Literal["basic", "standard", "deep"] = "standard"
    use_llm_validator: Optional[bool] = None

    @model_validator(mode="after")
    def require_diagram_input(self) -> "DesignReviewRequest":
        text = (self.diagram_text or "").strip()
        image = (self.diagram_image_base64 or "").strip()
        if not text and not image:
            raise ValueError("Provide diagram_text and/or diagram_image_base64.")
        return self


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
    validation: Optional[DiagramValidationResult] = None
    image_parsed: bool = False
