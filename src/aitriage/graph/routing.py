"""Conditional-edge decisions for the LangGraph StateGraph."""
from __future__ import annotations

from aitriage.config import Settings
from aitriage.graph.state import FindingState


def should_review(state: FindingState) -> str:
    """Route to 'review' when the Analyzer output is not trustworthy enough.

    Escalation fires (OR):
      - confidence < threshold
      - verdict == UNCERTAIN
      - verdict == FALSE_POSITIVE AND no counter_example provided
    """
    threshold = Settings.load().confidence_threshold
    analysis = state.get("analysis")
    if analysis is None:
        return "collect"
    if analysis.confidence < threshold:
        return "review"
    if analysis.verdict == "UNCERTAIN":
        return "review"
    if analysis.verdict == "FALSE_POSITIVE" and not analysis.counter_example:
        return "review"
    return "collect"
