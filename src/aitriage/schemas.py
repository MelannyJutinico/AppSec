from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


Verdict = Literal["TRUE_POSITIVE", "FALSE_POSITIVE", "UNCERTAIN"]
Severity = Literal["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]
VulnType = Literal["SQL Injection", "SSRF", "Command Injection"]


class Finding(BaseModel):
    id: str
    type: str
    sink_line: int
    source_line: int
    message: str
    file: str = "sample.py"


class FindingsFile(BaseModel):
    vulnerabilities: list[Finding]


class CodeLocation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    file: str
    function: Optional[str] = None
    line: int
    snippet: str


class SourceToSink(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: CodeLocation
    sink: CodeLocation
    path: list[str] = Field(
        default_factory=list,
        description="Human-readable steps from source to sink",
    )


class CodeEvidence(BaseModel):
    """Deterministic evidence extracted BEFORE calling the LLM."""

    file: str
    enclosing_function_name: Optional[str] = None
    enclosing_function_code: Optional[str] = None
    enclosing_function_start_line: Optional[int] = None
    source_snippet: str
    sink_snippet: str


class Analysis(BaseModel):
    """Structured output of the Analyzer agent."""

    model_config = ConfigDict(extra="forbid")

    verdict: Verdict
    confidence: float = Field(ge=0.0, le=1.0)
    severity: Severity
    reasoning: str
    sanitizers_found: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    counter_example: Optional[str] = Field(
        default=None,
        description="If FALSE_POSITIVE: concrete reason the sink cannot be exploited.",
    )
    source_to_sink: SourceToSink
    evidence_lines: list[tuple[int, int]] = Field(default_factory=list)
    owasp_refs: list[str] = Field(default_factory=list)


class Review(BaseModel):
    """Structured output of the Reviewer agent (only for escalated findings)."""

    model_config = ConfigDict(extra="forbid")

    final_verdict: Verdict
    agrees_with_analyzer: bool
    rationale: str
    additional_evidence: list[str] = Field(default_factory=list)


class FindingVerdict(BaseModel):
    """Final aggregated per-finding result rendered into the report."""

    id: str
    type: str
    verdict: Verdict
    confidence: float
    severity: Severity
    priority_rank: int = 0
    priority_score: int = 0
    source_to_sink: SourceToSink
    sanitizers_found: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    counter_example: Optional[str] = None
    reasoning: str
    evidence_lines: list[tuple[int, int]] = Field(default_factory=list)
    owasp_refs: list[str] = Field(default_factory=list)
    review: Optional[Review] = None
    escalated: bool = False
    original_message: str = ""


class ReportSummary(BaseModel):
    total: int
    true_positive: int
    false_positive: int
    uncertain: int
    escalated_to_reviewer: int


class Report(BaseModel):
    metadata: dict
    summary: ReportSummary
    findings: list[FindingVerdict]
