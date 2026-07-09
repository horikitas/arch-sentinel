from app.agents.scoring import score_from_findings
from app.models.design_review import (
    DesignFinding,
    DesignReviewRequest,
    DesignReviewResponse,
)


class SecurityAgent:
    def review(self, request: DesignReviewRequest) -> DesignReviewResponse:
        findings: list[DesignFinding] = []
        diagram = request.diagram_text.lower()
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

        return DesignReviewResponse(
            agent="security-agent",
            score=score,
            summary=f"Security review found {len(findings)} issue(s).",
            findings=findings,
            recommendations=[finding.recommendation for finding in findings],
        )
