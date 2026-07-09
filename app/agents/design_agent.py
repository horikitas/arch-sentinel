from app.agents.scoring import score_from_findings
from app.models.design_review import (
    DesignReviewRequest,
    DesignReviewResponse,
    DesignFinding,
)


class DesignAgent:
    def review(self, request: DesignReviewRequest) -> DesignReviewResponse:
        findings = []

        diagram = request.diagram_text.lower()

        if "database" in diagram and diagram.count("database") == 1:
            findings.append(
                DesignFinding(
                    severity="HIGH",
                    category="Availability",
                    issue="Architecture appears to rely on a single database.",
                    impact="Database failure may impact the entire system.",
                    recommendation="Consider replicas, failover, backups, and service-owned data boundaries.",
                )
            )

        if "queue" not in diagram and "kafka" not in diagram:
            findings.append(
                DesignFinding(
                    severity="MEDIUM",
                    category="Scalability",
                    issue="No asynchronous processing component is visible.",
                    impact="Traffic spikes may directly overload downstream services.",
                    recommendation="Consider queues or event streaming for heavy or retryable workflows.",
                )
            )

        score = score_from_findings(findings)

        return DesignReviewResponse(
            agent="design-agent",
            score=score,
            summary="Initial design review completed.",
            findings=findings,
            recommendations=[finding.recommendation for finding in findings],
        )