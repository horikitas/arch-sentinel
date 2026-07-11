from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class DiagramValidationResult(BaseModel):
    is_valid: bool
    score: int = Field(ge=0, le=100)
    reasons: List[str] = Field(default_factory=list)
    validator: Literal["rule-based", "llm", "pipeline"] = "pipeline"
    diagram_text: Optional[str] = None


class DiagramValidationLLMOutput(BaseModel):
    is_valid: bool
    score: int = Field(ge=0, le=100)
    reasons: List[str] = Field(default_factory=list)
    summary: str


class PreparedReviewInput(BaseModel):
    diagram_text: str
    context: Optional[str] = None
    review_depth: Literal["basic", "standard", "deep"] = "standard"
    validation: DiagramValidationResult
    image_parsed: bool = False
