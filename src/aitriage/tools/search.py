"""Project-level text search via ripgrep.

Requires ``rg`` on PATH. Install: https://github.com/BurntSushi/ripgrep
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


class RipgrepMissingError(RuntimeError):
    """Raised when ``rg`` is not found on PATH."""


def grep_project(project_root: str, pattern: str, glob: str = "*.py") -> list[dict]:
    rg = shutil.which("rg")
    if rg is None:
        raise RipgrepMissingError("ripgrep (`rg`) is required but not found on PATH.")

    root = Path(project_root).resolve()
    if not root.exists():
        return []

    proc = subprocess.run(
        [rg, "--no-heading", "--line-number", "--color=never",
         "-g", glob, pattern, str(root)],
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )

    results: list[dict] = []
    for raw in proc.stdout.splitlines():
        parts = raw.split(":", 2)
        if len(parts) < 3:
            continue
        path_s, line_s, match = parts
        try:
            rel = str(Path(path_s).resolve().relative_to(root))
        except ValueError:
            rel = path_s
        try:
            results.append({"file": rel, "line": int(line_s), "match": match.strip()})
        except ValueError:
            continue
    return results[:200]
