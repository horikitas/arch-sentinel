from app.agents.scoring import score_from_findings
from app.models.design_review import (
    DesignFinding,
    DesignReviewRequest,
    DesignReviewResponse,
)


class ResiliencyAgent:
    def review(self, request: DesignReviewRequest) -> DesignReviewResponse:
        findings: list[DesignFinding] = []
        diagram = request.diagram_text.lower()

        resilience_keywords = (
            "circuit breaker",
            "circuit-breaker",
            "retry",
            "timeout",
            "bulkhead",
            "fallback",
        )
        if not any(keyword in diagram for keyword in resilience_keywords):
            findings.append(
                DesignFinding(
                    severity="MEDIUM",
                    category="Resiliency",
                    issue="No fault-isolation patterns are described.",
                    impact="Downstream failures may cascade across services.",
                    recommendation="Add retries with backoff, timeouts, and circuit breakers.",
                )
            )

        async_keywords = ("queue", "kafka", "pubsub", "event", "stream")
        if not any(keyword in diagram for keyword in async_keywords):
            findings.append(
                DesignFinding(
                    severity="MEDIUM",
                    category="Resiliency",
                    issue="Critical workflows appear fully synchronous.",
                    impact="Slow or failing dependencies can block user-facing requests.",
                    recommendation="Decouple long-running work with queues or event streams.",
                )
            )

        health_keywords = ("health check", "health-check", "readiness", "liveness")
        if not any(keyword in diagram for keyword in health_keywords):
            findings.append(
                DesignFinding(
                    severity="LOW",
                    category="Resiliency",
                    issue="Health checks are not mentioned.",
                    impact="Unhealthy instances may keep receiving traffic.",
                    recommendation="Expose readiness/liveness probes and wire them to the orchestrator.",
                )
            )

        score = score_from_findings(findings)

        return DesignReviewResponse(
            agent="resiliency-agent",
            score=score,
            summary=f"Resiliency review found {len(findings)} issue(s).",
            findings=findings,
            recommendations=[finding.recommendation for finding in findings],
        )
