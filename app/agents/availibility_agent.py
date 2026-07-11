import logging

from langchain_core.runnables import Runnable

from app.agents.scoring import score_from_findings
from app.models.availability_agent_review import AvailabilityAgentLLMOutput
from app.models.design_review import (
    DesignFinding,
    DesignReviewRequest,
    DesignReviewResponse,
)
from app.prompts.availability_review import AVAILABILITY_REVIEW_PROMPT
from app.services.llm import get_chat_model

logger = logging.getLogger(__name__)


class AvailabilityAgent:
    def __init__(self) -> None:
        self._llm_chain = self._build_llm_chain()

    def _build_llm_chain(self) -> Runnable | None:
        chat_model = get_chat_model()
        if chat_model is None:
            return None

        structured_model = chat_model.with_structured_output(AvailabilityAgentLLMOutput)
        return AVAILABILITY_REVIEW_PROMPT | structured_model

    def review(self, request: DesignReviewRequest) -> DesignReviewResponse:
        if self._llm_chain is not None:
            try:
                logger.info("availability-agent: calling LLM")
                return self._llm_review(request)
            except Exception:
                logger.exception(
                    "availability-agent: LLM call failed, falling back to rule-based review"
                )
                return self._rule_based_review(request)

        logger.info("availability-agent: LLM unavailable, using rule-based review")
        return self._rule_based_review(request)

    def _llm_review(self, request: DesignReviewRequest) -> DesignReviewResponse:
        result: AvailabilityAgentLLMOutput = self._llm_chain.invoke(
            {
                "diagram_text": request.diagram_text,
                "context": request.context or "No additional context provided.",
            }
        )

        findings = result.findings
        score = score_from_findings(findings)
        logger.info(
            "availability-agent: LLM review completed with %s finding(s)",
            len(findings),
        )

        return DesignReviewResponse(
            agent="availability-agent",
            score=score,
            summary=f"LLM availability review: {result.summary}",
            findings=findings,
            recommendations=[finding.recommendation for finding in findings],
        )

    def _rule_based_review(self, request: DesignReviewRequest) -> DesignReviewResponse:
        findings: list[DesignFinding] = []
        diagram = (request.diagram_text or "").lower()

        lb_keywords = ("load balancer", "load-balancer", "alb", "nlb", "elb")
        if not any(keyword in diagram for keyword in lb_keywords):
            findings.append(
                DesignFinding(
                    severity="HIGH",
                    category="Availability",
                    issue="No load balancer is described.",
                    impact="A single instance failure can take the service offline.",
                    recommendation="Front stateless services with a load balancer and multiple instances.",
                )
            )

        if "database" in diagram and "replica" not in diagram and "failover" not in diagram:
            findings.append(
                DesignFinding(
                    severity="HIGH",
                    category="Availability",
                    issue="Database high availability is not described.",
                    impact="Primary database failure may cause extended downtime.",
                    recommendation="Add replicas, automated failover, and tested backup restore.",
                )
            )

        region_keywords = ("multi-region", "multi region", "active-active", "active/passive")
        if not any(keyword in diagram for keyword in region_keywords):
            findings.append(
                DesignFinding(
                    severity="MEDIUM",
                    category="Availability",
                    issue="No multi-region or disaster recovery topology is visible.",
                    impact="Regional outages may be hard to recover from quickly.",
                    recommendation="Document RTO/RPO targets and add cross-region failover where needed.",
                )
            )

        score = score_from_findings(findings)
        logger.info(
            "availability-agent: rule-based review completed with %s finding(s)",
            len(findings),
        )

        return DesignReviewResponse(
            agent="availability-agent",
            score=score,
            summary=f"Rule-based availability review found {len(findings)} issue(s).",
            findings=findings,
            recommendations=[finding.recommendation for finding in findings],
        )
