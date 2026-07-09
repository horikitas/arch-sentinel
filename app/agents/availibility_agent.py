from app.agents.scoring import score_from_findings
from app.models.design_review import (
    DesignFinding,
    DesignReviewRequest,
    DesignReviewResponse,
)


class AvailabilityAgent:
    def review(self, request: DesignReviewRequest) -> DesignReviewResponse:
        findings: list[DesignFinding] = []
        diagram = request.diagram_text.lower()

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

        return DesignReviewResponse(
            agent="availability-agent",
            score=score,
            summary=f"Availability review found {len(findings)} issue(s).",
            findings=findings,
            recommendations=[finding.recommendation for finding in findings],
        )
