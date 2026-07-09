from app.agents.scoring import score_from_findings
from app.models.design_review import (
    DesignFinding,
    DesignReviewRequest,
    DesignReviewResponse,
)


class CostAgent:
    def review(self, request: DesignReviewRequest) -> DesignReviewResponse:
        findings: list[DesignFinding] = []
        diagram = request.diagram_text.lower()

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

        return DesignReviewResponse(
            agent="cost-agent",
            score=score,
            summary=f"Cost review found {len(findings)} issue(s).",
            findings=findings,
            recommendations=[finding.recommendation for finding in findings],
        )
