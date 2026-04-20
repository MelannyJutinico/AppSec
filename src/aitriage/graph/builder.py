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
from aitriage.progress import get_tracker


@lru_cache(maxsize=1)
def _subgraph():
    return build_finding_subgraph()


def _process_finding(state: FindingState) -> dict:
    """Invoke the per-finding subgraph, streaming node transitions to the tracker."""
    tracker = get_tracker()
    finding_id = state["finding"].id
    final_state: dict = {}

    for mode, data in _subgraph().stream(
        state, stream_mode=["updates", "values"]
    ):
        if mode == "updates":
            if tracker is None:
                continue
            for node_name in data:
                tracker.update(finding_id, stage=node_name)
        elif mode == "values":
            final_state = data

    verdict = final_state.get("verdict")
    if tracker is not None and verdict is not None:
        tracker.update(
            finding_id,
            stage="done",
            verdict=verdict.verdict,
            escalated=verdict.escalated,
        )
    return {"results": [verdict]} if verdict is not None else {}


def build_graph():
    g: StateGraph = StateGraph(OrchestratorState)

    g.add_node("load_findings", load_findings)
    g.add_node("process_finding", _process_finding, input=FindingState)

    g.add_edge(START, "load_findings")
    g.add_conditional_edges("load_findings", fanout, ["process_finding"])
    g.add_edge("process_finding", END)

    return g.compile()
