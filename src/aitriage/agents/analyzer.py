"""Build the Analyzer LLM: structured output against the ``Analysis`` schema."""
from __future__ import annotations

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel
from langchain_core.runnables import Runnable

from aitriage.config import Settings
from aitriage.schemas import Analysis


def build_analyzer(model: str, temperature: float = 0.0) -> Runnable:
    """Return a runnable that maps messages → ``Analysis`` (pydantic)."""
    kwargs = {"temperature": temperature, "max_tokens": 2048}
    base_url = Settings.load().anthropic_base_url
    if base_url:
        kwargs["base_url"] = base_url
    llm: BaseChatModel = init_chat_model(
        model, model_provider="anthropic", **kwargs
    )
    return llm.with_structured_output(Analysis, method="json_schema")
