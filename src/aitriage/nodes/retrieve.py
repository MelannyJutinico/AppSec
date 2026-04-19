"""RAG node: fetch top-k OWASP/CWE chunks relevant to this finding."""
from __future__ import annotations

from aitriage.graph.state import FindingState
from aitriage.rag.query import query as rag_query


def retrieve(state: FindingState) -> dict:
    finding = state["finding"]
    q = f"{finding.type} in Python. {finding.message}"
    chunks = rag_query(text=q, vuln_type=finding.type, k=4)
    return {"retrieved": chunks}
