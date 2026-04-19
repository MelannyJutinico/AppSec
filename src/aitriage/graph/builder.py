"""Assemble the LangGraph StateGraph.

Flow:

    START → load_findings ─(fanout: Send)─► process_finding → END

`process_finding` invokes the per-finding subgraph (evidence → retrieve →
analyze → (review) → collect) in isolation, so concurrent branches don't
collide on shared channels.
"""
from __future__ import annotations

from functools import lru_cache

from langgraph.graph import END, START, StateGraph

from aitriage.graph.state import FindingState, OrchestratorState
from aitriage.graph.subgraph import build_finding_subgraph
from aitriage.nodes.ingest import fanout, load_findings


@lru_cache(maxsize=1)
def _subgraph():
    return build_finding_subgraph()


def _process_finding(state: FindingState) -> dict:
    final = _subgraph().invoke(state)
    verdict = final.get("verdict")
    return {"results": [verdict]} if verdict is not None else {}


def build_graph():
    g: StateGraph = StateGraph(OrchestratorState)

    g.add_node("load_findings", load_findings)
    g.add_node("process_finding", _process_finding, input=FindingState)

    g.add_edge(START, "load_findings")
    g.add_conditional_edges("load_findings", fanout, ["process_finding"])
    g.add_edge("process_finding", END)

    return g.compile()
