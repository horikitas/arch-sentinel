import logging

from langchain_core.runnables import Runnable

from app.agents.scoring import score_from_findings
from app.models.design_review import (
    DesignFinding,
    DesignReviewRequest,
    DesignReviewResponse,
)
from app.models.security_review import SecurityReviewLLMOutput
from app.prompts.security_review import SECURITY_REVIEW_PROMPT
from app.services.llm import get_chat_model

logger = logging.getLogger(__name__)


class SecurityAgent:
    def __init__(self) -> None:
        self._llm_chain = self._build_llm_chain()

    def _build_llm_chain(self) -> Runnable | None:
        chat_model = get_chat_model()
        if chat_model is None:
            return None

        structured_model = chat_model.with_structured_output(SecurityReviewLLMOutput)
        return SECURITY_REVIEW_PROMPT | structured_model

    def review(self, request: DesignReviewRequest) -> DesignReviewResponse:
        if self._llm_chain is not None:
            try:
                logger.info("security-agent: calling LLM")
                return self._llm_review(request)
            except Exception:
                logger.exception(
                    "security-agent: LLM call failed, falling back to rule-based review"
                )
                return self._rule_based_review(request)

        logger.info("security-agent: LLM unavailable, using rule-based review")
        return self._rule_based_review(request)

    def _llm_review(self, request: DesignReviewRequest) -> DesignReviewResponse:
        result: SecurityReviewLLMOutput = self._llm_chain.invoke(
            {
                "diagram_text": request.diagram_text,
                "context": request.context or "No additional context provided.",
            }
        )

        findings = result.findings
        score = score_from_findings(findings)
        logger.info(
            "security-agent: LLM review completed with %s finding(s)", len(findings)
        )

        return DesignReviewResponse(
            agent="security-agent",
            score=score,
            summary=f"LLM security review: {result.summary}",
            findings=findings,
            recommendations=[finding.recommendation for finding in findings],
        )

    def _rule_based_review(self, request: DesignReviewRequest) -> DesignReviewResponse:
        findings: list[DesignFinding] = []
        diagram = (request.diagram_text or "").lower()
        context = (request.context or "").lower()
        text = f"{diagram} {context}"

        auth_keywords = ("auth", "oauth", "jwt", "identity", "iam", "sso")
        if not any(keyword in text for keyword in auth_keywords):
            findings.append(
                DesignFinding(
                    severity="HIGH",
                    category="Security",
                    issue="No authentication mechanism is described.",
                    impact="Unauthenticated access may expose APIs and data.",
                    recommendation="Add an identity layer (OAuth2, JWT, or IAM) at the API gateway.",
                )
            )

        if "https" not in text and "tls" not in text and "encryption" not in text:
            findings.append(
                DesignFinding(
                    severity="MEDIUM",
                    category="Security",
                    issue="Transport or data encryption is not mentioned.",
                    impact="Data may be exposed in transit or at rest.",
                    recommendation="Enforce TLS for external traffic and encrypt sensitive data stores.",
                )
            )

        if "database" in text and "private" not in text and "vpc" not in text:
            findings.append(
                DesignFinding(
                    severity="HIGH",
                    category="Security",
                    issue="Database may be reachable outside a trusted network boundary.",
                    impact="Direct database exposure increases breach risk.",
                    recommendation="Place databases in private subnets with restricted security groups.",
                )
            )

        score = score_from_findings(findings)
        logger.info(
            "security-agent: rule-based review completed with %s finding(s)",
            len(findings),
        )

        return DesignReviewResponse(
            agent="security-agent",
            score=score,
            summary=f"Rule-based security review found {len(findings)} issue(s).",
            findings=findings,
            recommendations=[finding.recommendation for finding in findings],
        )
