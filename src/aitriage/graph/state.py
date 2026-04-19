"""LangGraph state definitions."""
from __future__ import annotations

import operator
from typing import Annotated, Optional, TypedDict

from aitriage.schemas import Analysis, CodeEvidence, Finding, FindingVerdict, Review


class OrchestratorState(TypedDict, total=False):
    """Top-level state: the whole run."""

    project_root: str
    findings_path: str
    findings: list[Finding]
    # Results accumulated from all parallel per-finding branches.
    results: Annotated[list[FindingVerdict], operator.add]


class FindingState(TypedDict, total=False):
    """Per-finding branch state (one instance per finding, in parallel)."""

    project_root: str
    finding: Finding
    evidence: CodeEvidence
    retrieved: list[dict]
    analysis: Analysis
    review: Optional[Review]
    verdict: FindingVerdict
