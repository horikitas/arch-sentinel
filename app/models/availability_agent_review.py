from pydantic import BaseModel

from app.models.design_review import DesignFinding


class AvailabilityAgentLLMOutput(BaseModel):
    summary: str
    findings: list[DesignFinding]
