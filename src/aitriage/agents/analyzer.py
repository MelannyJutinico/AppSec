"""Build the Analyzer LLM: Haiku + structured output against the ``Analysis`` schema."""
from __future__ import annotations

from langchain_anthropic import ChatAnthropic
from langchain_core.runnables import Runnable

from aitriage.config import Settings
from aitriage.schemas import Analysis


def build_analyzer(model: str, temperature: float = 0.0) -> Runnable:
    """Return a runnable that maps messages → ``Analysis`` (pydantic)."""
    kwargs = {"model": model, "temperature": temperature, "max_tokens": 2048}
    base_url = Settings.load().anthropic_base_url
    if base_url:
        kwargs["base_url"] = base_url
    llm = ChatAnthropic(**kwargs)
    return llm.with_structured_output(Analysis)
