import logging

from langchain_core.runnables import Runnable

from app.agents.scoring import score_from_findings
from app.models.cost_agent_review import CostAgentLLMOutput
from app.models.design_review import (
    DesignFinding,
    DesignReviewRequest,
    DesignReviewResponse,
)
from app.prompts.cost_review import COST_REVIEW_PROMPT
from app.services.llm import get_chat_model

logger = logging.getLogger(__name__)


class CostAgent:
    def __init__(self) -> None:
        self._llm_chain = self._build_llm_chain()

    def _build_llm_chain(self) -> Runnable | None:
        chat_model = get_chat_model()
        if chat_model is None:
            return None

        structured_model = chat_model.with_structured_output(CostAgentLLMOutput)
        return COST_REVIEW_PROMPT | structured_model

    def review(self, request: DesignReviewRequest) -> DesignReviewResponse:
        if self._llm_chain is not None:
            try:
                logger.info("cost-agent: calling LLM")
                return self._llm_review(request)
            except Exception:
                logger.exception(
                    "cost-agent: LLM call failed, falling back to rule-based review"
                )
                return self._rule_based_review(request)

        logger.info("cost-agent: LLM unavailable, using rule-based review")
        return self._rule_based_review(request)

    def _llm_review(self, request: DesignReviewRequest) -> DesignReviewResponse:
        result: CostAgentLLMOutput = self._llm_chain.invoke(
            {
                "diagram_text": request.diagram_text,
                "context": request.context or "No additional context provided.",
            }
        )

        findings = result.findings
        score = score_from_findings(findings)
        logger.info(
            "cost-agent: LLM review completed with %s finding(s)", len(findings)
        )

        return DesignReviewResponse(
            agent="cost-agent",
            score=score,
            summary=f"LLM cost review: {result.summary}",
            findings=findings,
            recommendations=[finding.recommendation for finding in findings],
        )

    def _rule_based_review(self, request: DesignReviewRequest) -> DesignReviewResponse:
        findings: list[DesignFinding] = []
        diagram = (request.diagram_text or "").lower()

        if diagram.count("database") > 1:
            findings.append(
                DesignFinding(
                    severity="MEDIUM",
                    category="Cost",
                    issue="Multiple databases detected without consolidation strategy.",
                    impact="Duplicate data stores increase licensing, backup, and ops cost.",
                    recommendation="Consolidate where possible or document why separate stores are required.",
                )
            )

        cache_keywords = ("cache", "redis", "memcached", "cdn")
        if not any(keyword in diagram for keyword in cache_keywords):
            findings.append(
                DesignFinding(
                    severity="MEDIUM",
                    category="Cost",
                    issue="No caching layer is visible.",
                    impact="Repeated reads increase compute and database spend.",
                    recommendation="Add caching for hot read paths and static assets.",
                )
            )

        scale_keywords = ("autoscale", "auto-scale", "autoscaler", "hpa", "serverless")
        if not any(keyword in diagram for keyword in scale_keywords):
            findings.append(
                DesignFinding(
                    severity="LOW",
                    category="Cost",
                    issue="No autoscaling or serverless pattern is described.",
                    impact="Fixed capacity may lead to over-provisioning during low traffic.",
                    recommendation="Use autoscaling groups or serverless compute for variable workloads.",
                )
            )

        score = score_from_findings(findings)
        logger.info(
            "cost-agent: rule-based review completed with %s finding(s)",
            len(findings),
        )

        return DesignReviewResponse(
            agent="cost-agent",
            score=score,
            summary=f"Rule-based cost review found {len(findings)} issue(s).",
            findings=findings,
            recommendations=[finding.recommendation for finding in findings],
        )
