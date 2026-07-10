from pydantic import BaseModel

from app.models.design_review import DesignFinding


class CostAgentLLMOutput(BaseModel):
    summary: str
    findings: list[DesignFinding]
