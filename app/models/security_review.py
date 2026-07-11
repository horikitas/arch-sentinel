from pydantic import BaseModel

from app.models.design_review import DesignFinding


class SecurityReviewLLMOutput(BaseModel):
    summary: str
    findings: list[DesignFinding]
