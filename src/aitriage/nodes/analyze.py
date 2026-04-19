"""Analyzer node: Haiku + structured output against ``Analysis``."""
from __future__ import annotations

import json

from aitriage.agents.analyzer import build_analyzer
from aitriage.config import Settings
from aitriage.graph.state import FindingState
from aitriage.prompts import load_analyzer_prompt, load_few_shots
from aitriage.schemas import Analysis


def _render_user_message(state: FindingState) -> str:
    finding = state["finding"]
    evidence = state.get("evidence")
    retrieved = state.get("retrieved") or []

    ev_block = ""
    if evidence:
        ev_block = (
            f"Enclosing function: `{evidence.enclosing_function_name or '<module-level>'}` "
            f"(starts line {evidence.enclosing_function_start_line}).\n\n"
            "```python\n"
            f"{evidence.enclosing_function_code or '(not available)'}\n"
            "```\n\n"
            f"Source snippet (line {finding.source_line}):\n```\n{evidence.source_snippet}\n```\n\n"
            f"Sink snippet (line {finding.sink_line}):\n```\n{evidence.sink_snippet}\n```"
        )

    rag_block = ""
    if retrieved:
        rag_block = "\n\n".join(
            f"### {c.get('heading', '')} ({c.get('source', '')})\n{c.get('text', '')}"
            for c in retrieved[:4]
        )

    return (
        f"## SAST finding\n"
        f"- id: {finding.id}\n"
        f"- type: {finding.type}\n"
        f"- file: {finding.file}\n"
        f"- source_line: {finding.source_line}\n"
        f"- sink_line: {finding.sink_line}\n"
        f"- message: {finding.message}\n\n"
        f"## Evidence\n{ev_block}\n\n"
        f"## OWASP/CWE knowledge (retrieved)\n{rag_block or '(no chunks retrieved)'}\n\n"
        f"Produce the `Analysis` object now."
    )


def analyze(state: FindingState) -> dict:
    settings = Settings.load()
    analyzer = build_analyzer(settings.model_fast)

    finding = state["finding"]
    system = load_analyzer_prompt()
    few_shots = load_few_shots(finding.type)
    if few_shots:
        system = f"{system}\n\n# Calibration examples\n\n{few_shots}"

    user = _render_user_message(state)

    result: Analysis = analyzer.invoke(
        [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
    )
    return {"analysis": result}
