"""Parse ``findings.json`` and fan-out one branch per finding via Send API."""
from __future__ import annotations

import json
from pathlib import Path

from langgraph.types import Send

from aitriage.graph.state import OrchestratorState
from aitriage.schemas import Finding, FindingsFile


def load_findings(state: OrchestratorState) -> dict:
    path = Path(state["findings_path"])
    raw = json.loads(path.read_text(encoding="utf-8"))
    parsed = FindingsFile.model_validate(raw)
    # Auto-default file= if missing (challenge's sample uses implicit sample.py)
    findings: list[Finding] = []
    for f in parsed.vulnerabilities:
        if not f.file or f.file == "sample.py":
            root = Path(state["project_root"])
            pyfiles = list(root.glob("*.py"))
            if len(pyfiles) == 1:
                f = f.model_copy(update={"file": pyfiles[0].name})
        findings.append(f)
    return {"findings": findings}


def fanout(state: OrchestratorState) -> list[Send]:
    """Emit one Send per finding to the 'evidence' node with a FindingState."""
    return [
        Send(
            "process_finding",
            {"project_root": state["project_root"], "finding": finding},
        )
        for finding in state["findings"]
    ]
