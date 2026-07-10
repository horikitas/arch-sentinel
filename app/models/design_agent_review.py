from pydantic import BaseModel

from app.models.design_review import DesignFinding


class DesignAgentLLMOutput(BaseModel):
    summary: str
    findings: list[DesignFinding]
