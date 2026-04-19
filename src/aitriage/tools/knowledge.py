"""OWASP/CWE knowledge lookup — thin wrapper over the RAG layer."""
from __future__ import annotations

from typing import Optional


def owasp_search(query: str, vuln_type: Optional[str] = None, k: int = 4) -> list[dict]:
    from aitriage.rag.query import query as rag_query

    return rag_query(text=query, vuln_type=vuln_type, k=k)
