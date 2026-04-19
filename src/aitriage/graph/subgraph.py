"""Per-finding subgraph: evidence → retrieve → analyze → (review) → collect."""
from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from aitriage.graph.routing import should_review
from aitriage.graph.state import FindingState
from aitriage.nodes.analyze import analyze
from aitriage.nodes.collect import collect
from aitriage.nodes.evidence import build_evidence
from aitriage.nodes.retrieve import retrieve
from aitriage.nodes.review import review


def build_finding_subgraph():
    g: StateGraph = StateGraph(FindingState)
    g.add_node("evidence", build_evidence)
    g.add_node("retrieve", retrieve)
    g.add_node("analyze", analyze)
    g.add_node("review", review)
    g.add_node("collect", collect)

    g.add_edge(START, "evidence")
    g.add_edge("evidence", "retrieve")
    g.add_edge("retrieve", "analyze")
    g.add_conditional_edges(
        "analyze",
        should_review,
        {"review": "review", "collect": "collect"},
    )
    g.add_edge("review", "collect")
    g.add_edge("collect", END)

    return g.compile()
