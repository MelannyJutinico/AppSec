"""Build the Reviewer agent: Sonnet + MCP tools + structured Review output."""
from __future__ import annotations

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel
from langchain_core.tools import BaseTool
from langgraph.prebuilt import create_react_agent

from aitriage.config import Settings
from aitriage.schemas import Review


def build_reviewer(model: str, tools: list[BaseTool], system_prompt: str):
    """Return a ReAct agent that loops over MCP tools and emits a ``Review``.

    The prebuilt ``create_react_agent`` accepts ``response_format`` which adds a
    final structured-output step internally; the resulting state contains the
    parsed Pydantic object under the ``structured_response`` key.
    """
    kwargs = {"temperature": 0.0, "max_tokens": 3072}
    base_url = Settings.load().anthropic_base_url
    if base_url:
        kwargs["base_url"] = base_url
    llm: BaseChatModel = init_chat_model(
        model, model_provider="anthropic", **kwargs
    )
    return create_react_agent(
        llm,
        tools=tools,
        prompt=system_prompt,
        response_format=Review,
    )
