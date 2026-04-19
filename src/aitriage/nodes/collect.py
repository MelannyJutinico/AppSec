"""Collect: merge Analyzer + (optional) Reviewer into a FindingVerdict and emit."""
from __future__ import annotations

from aitriage.graph.state import FindingState
from aitriage.schemas import FindingVerdict


_SEVERITY_SCORE = {
    "CRITICAL": 90,
    "HIGH": 70,
    "MEDIUM": 50,
    "LOW": 25,
    "INFO": 10,
}


def _priority_score(severity: str, verdict: str, confidence: float) -> int:
    base = _SEVERITY_SCORE.get(severity, 25)
    if verdict == "TRUE_POSITIVE":
        mult = 1.0
    elif verdict == "UNCERTAIN":
        mult = 0.5
    else:
        mult = 0.1
    return int(round(base * mult * max(0.2, confidence)))


def collect(state: FindingState) -> dict:
    finding = state["finding"]
    analysis = state["analysis"]
    review = state.get("review")

    verdict = review.final_verdict if review else analysis.verdict
    escalated = review is not None

    fv = FindingVerdict(
        id=finding.id,
        type=finding.type,
        verdict=verdict,
        confidence=analysis.confidence,
        severity=analysis.severity,
        priority_score=_priority_score(analysis.severity, verdict, analysis.confidence),
        source_to_sink=analysis.source_to_sink,
        sanitizers_found=analysis.sanitizers_found,
        assumptions=analysis.assumptions,
        counter_example=analysis.counter_example,
        reasoning=analysis.reasoning,
        evidence_lines=analysis.evidence_lines,
        owasp_refs=analysis.owasp_refs,
        review=review,
        escalated=escalated,
        original_message=finding.message,
    )
    return {"verdict": fv}
