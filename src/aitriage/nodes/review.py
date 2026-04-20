"""Reviewer node: Sonnet + MCP tools, only runs for escalated findings."""
from __future__ import annotations

import asyncio

from langchain_mcp_adapters.tools import load_mcp_tools

from aitriage.agents.reviewer import build_reviewer
from aitriage.config import Settings
from aitriage.graph.state import FindingState
from aitriage.mcp.client import build_client
from aitriage.prompts import load_reviewer_prompt
from aitriage.schemas import Review


def _render_user_message(state: FindingState) -> str:
    finding = state["finding"]
    analysis = state["analysis"]
    evidence = state.get("evidence")
    return (
        f"## Finding under review\n"
        f"- id: {finding.id}, type: {finding.type}, file: {finding.file}\n"
        f"- source_line: {finding.source_line}, sink_line: {finding.sink_line}\n\n"
        f"## Analyzer output\n"
        f"- verdict: {analysis.verdict}\n"
        f"- confidence: {analysis.confidence}\n"
        f"- reasoning: {analysis.reasoning}\n"
        f"- sanitizers_found: {analysis.sanitizers_found}\n"
        f"- counter_example: {analysis.counter_example}\n"
        f"- assumptions: {analysis.assumptions}\n\n"
        f"## Pre-computed evidence\n"
        f"Enclosing function `{(evidence.enclosing_function_name if evidence else None)}`:\n"
        f"```python\n{(evidence.enclosing_function_code if evidence else '')}\n```\n\n"
        f"Use tools only if you need information not present above. "
        f"Then emit the final ``Review`` object: final_verdict, agrees_with_analyzer, "
        f"rationale, and additional_evidence (can be empty)."
    )


async def _run_review_async(state: FindingState, settings: Settings) -> Review:
    """Open a live MCP session, load tools, and drive the ReAct agent async.

    Why the ``async with`` scope: MCP tools returned by ``load_mcp_tools``
    only work while the session is alive. Closing the session (exiting the
    ``with``) before the agent finishes would hang the first tool call.
    Also, the tools are async-only — the agent must be driven with
    ``ainvoke`` to avoid ``NotImplementedError: StructuredTool does not
    support sync invocation``.
    """
    client = build_client(state["project_root"])
    async with client.session("aitriage") as session:
        tools = await load_mcp_tools(session)
        agent = build_reviewer(
            settings.model_deep,
            tools=tools,
            system_prompt=load_reviewer_prompt(),
        )
        user = _render_user_message(state)
        result = await agent.ainvoke(
            {"messages": [{"role": "user", "content": user}]}
        )
    return result["structured_response"]


def review(state: FindingState) -> dict:
    settings = Settings.load()
    review_obj = asyncio.run(_run_review_async(state, settings))
    return {"review": review_obj}
