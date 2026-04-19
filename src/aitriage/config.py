"""Runtime configuration (env vars + defaults)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    model_fast: str
    model_deep: str
    confidence_threshold: float
    anthropic_base_url: Optional[str]
    rag_store_path: Path
    rag_docs_path: Path
    prompts_path: Path
    templates_path: Path

    @classmethod
    def load(cls) -> "Settings":
        root = _repo_root()
        return cls(
            model_fast=os.environ.get("AITRIAGE_MODEL_FAST", "claude-haiku-4-5-20251001"),
            model_deep=os.environ.get("AITRIAGE_MODEL_DEEP", "claude-sonnet-4-6"),
            confidence_threshold=float(
                os.environ.get("AITRIAGE_CONFIDENCE_THRESHOLD", "0.75")
            ),
            anthropic_base_url=(
                os.environ.get("ANTHROPIC_BASE_URL")
                or os.environ.get("ANTHROPIC_API_URL")
                or None
            ),
            rag_store_path=Path(
                os.environ.get("AITRIAGE_RAG_STORE", root / "data" / "vectorstore")
            ),
            rag_docs_path=Path(os.environ.get("AITRIAGE_RAG_DOCS", root / "rag_docs")),
            prompts_path=Path(os.environ.get("AITRIAGE_PROMPTS", root / "prompts")),
            templates_path=Path(__file__).resolve().parent / "reporting" / "templates",
        )
