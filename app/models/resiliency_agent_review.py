from pydantic import BaseModel

from app.models.design_review import DesignFinding


class ResiliencyAgentLLMOutput(BaseModel):
    summary: str
    findings: list[DesignFinding]
