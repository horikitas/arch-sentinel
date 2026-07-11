import logging
import re

from app.models.design_review import DesignReviewRequest
from app.models.validation import DiagramValidationResult

logger = logging.getLogger(__name__)

ARCHITECTURE_KEYWORDS = (
    "api",
    "gateway",
    "service",
    "microservice",
    "database",
    "db",
    "postgres",
    "mysql",
    "mongo",
    "redis",
    "cache",
    "queue",
    "kafka",
    "sqs",
    "pubsub",
    "load balancer",
    "alb",
    "nlb",
    "elb",
    "cdn",
    "client",
    "frontend",
    "backend",
    "auth",
    "oauth",
    "jwt",
    "s3",
    "bucket",
    "lambda",
    "serverless",
    "kubernetes",
    "k8s",
    "container",
    "vpc",
    "subnet",
    "region",
    "availability zone",
    "message",
    "event",
    "stream",
    "worker",
    "broker",
)

CONNECTION_PATTERNS = (
    r"->",
    r"-->",
    r"=>",
    r"←",
    r"→",
    r"\bto\b",
    r"\bcalls?\b",
    r"\bconnects?\b",
    r"\bvia\b",
)

CODE_LIKE_PATTERNS = (
    r"\bdef\s+\w+\s*\(",
    r"\bclass\s+\w+\s*[:({]",
    r"\bimport\s+\w+",
    r"\bfunction\s+\w+\s*\(",
    r"\bconsole\.log\b",
    r"\bpublic\s+static\s+void\b",
)

MIN_LENGTH = 20
MIN_KEYWORD_HITS = 2
MIN_PASS_SCORE = 55


class RuleBasedDiagramValidator:
    """Cheap in-house checks that a diagram looks like high-level architecture."""

    def validate(self, request: DesignReviewRequest) -> DiagramValidationResult:
        text = (request.diagram_text or "").strip()
        reasons: list[str] = []
        score = 100

        if len(text) < MIN_LENGTH:
            reasons.append(
                f"Diagram text is too short ({len(text)} chars); "
                "need a high-level component description."
            )
            score -= 40

        lowered = text.lower()
        keyword_hits = [kw for kw in ARCHITECTURE_KEYWORDS if kw in lowered]
        if len(keyword_hits) < MIN_KEYWORD_HITS:
            reasons.append(
                "Too few architecture component keywords "
                f"(found {len(keyword_hits)}, need at least {MIN_KEYWORD_HITS})."
            )
            score -= 30
        else:
            reasons.append(
                f"Found architecture keywords: {', '.join(keyword_hits[:8])}."
            )

        has_connection = any(
            re.search(pattern, lowered) for pattern in CONNECTION_PATTERNS
        )
        if not has_connection:
            reasons.append(
                "No component relationships found "
                "(expected arrows like '->' or words like 'calls'/'connects')."
            )
            score -= 20
        else:
            reasons.append("Detected component relationships.")

        code_hits = [
            pattern
            for pattern in CODE_LIKE_PATTERNS
            if re.search(pattern, text, flags=re.IGNORECASE)
        ]
        if code_hits:
            reasons.append(
                "Looks like source code rather than a high-level architecture diagram."
            )
            score -= 35

        if "class diagram" in lowered or "uml sequence" in lowered:
            reasons.append(
                "Looks like a low-level UML/class/sequence diagram, "
                "not a system architecture overview."
            )
            score -= 25

        score = max(0, min(100, score))
        is_valid = score >= MIN_PASS_SCORE and len(keyword_hits) >= MIN_KEYWORD_HITS

        if is_valid and not reasons:
            reasons.append("Diagram passed rule-based architecture checks.")

        result = DiagramValidationResult(
            is_valid=is_valid,
            score=score,
            reasons=reasons,
            validator="rule-based",
            diagram_text=text,
        )
        logger.info(
            "rule-based-validator: is_valid=%s score=%s",
            result.is_valid,
            result.score,
        )
        return result
