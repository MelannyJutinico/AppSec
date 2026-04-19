"""Load prompt markdown files from the repo ``prompts/`` directory."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from aitriage.config import Settings

_VULN_KEY = {
    "SQL Injection": "sqli",
    "SSRF": "ssrf",
    "Command Injection": "cmdi",
}


def _prompts_root(settings: Optional[Settings] = None) -> Path:
    return (settings or Settings.load()).prompts_path


def load_analyzer_prompt() -> str:
    return (_prompts_root() / "analyzer_system.md").read_text(encoding="utf-8")


def load_reviewer_prompt() -> str:
    return (_prompts_root() / "reviewer_system.md").read_text(encoding="utf-8")


def load_few_shots(vuln_type: str) -> str:
    """Return one TP + one FP few-shot concatenated, or empty string if none."""
    key = _VULN_KEY.get(vuln_type)
    if not key:
        return ""
    base = _prompts_root() / "few_shots"
    parts: list[str] = []
    for tag in ("tp", "fp"):
        path = base / f"{key}_{tag}.md"
        if path.exists():
            parts.append(path.read_text(encoding="utf-8"))
    return "\n\n---\n\n".join(parts)
