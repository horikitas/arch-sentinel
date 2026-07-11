from app.models.design_review import DesignFinding

SEVERITY_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}


def score_from_findings(findings: list[DesignFinding], penalty: int = 12) -> int:
    return max(100 - len(findings) * penalty, 0)


def sort_findings(findings: list[DesignFinding]) -> list[DesignFinding]:
    return sorted(findings, key=lambda f: SEVERITY_ORDER[f.severity])
