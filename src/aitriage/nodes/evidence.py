"""Deterministic evidence gatherer.

Runs BEFORE any LLM call so the Analyzer reasons over resolved code rather
than searching blindly. Extracts the smallest enclosing function around the
sink (via ast) plus small code windows around source and sink. Any semantic
judgment about the code is left to the LLM.
"""
from __future__ import annotations

from aitriage.graph.state import FindingState
from aitriage.schemas import CodeEvidence
from aitriage.tools.code import get_enclosing_function, read_code_window


def build_evidence(state: FindingState) -> dict:
    finding = state["finding"]
    project_root = state["project_root"]
    file = finding.file

    enclosing = get_enclosing_function(project_root, file, finding.sink_line)
    source_snippet = read_code_window(project_root, file, finding.source_line, span=5)
    sink_snippet = read_code_window(project_root, file, finding.sink_line, span=5)

    evidence = CodeEvidence(
        file=file,
        enclosing_function_name=enclosing.get("name"),
        enclosing_function_code=enclosing.get("code") or None,
        enclosing_function_start_line=enclosing.get("start_line"),
        source_snippet=source_snippet,
        sink_snippet=sink_snippet,
    )
    return {"evidence": evidence}
