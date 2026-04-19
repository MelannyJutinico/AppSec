"""Code-inspection tools: read line windows and extract enclosing functions."""
from __future__ import annotations

import ast
from pathlib import Path


def _resolve(project_root: str, file: str) -> Path:
    root = Path(project_root).resolve()
    candidate = Path(file)
    if candidate.is_absolute() and candidate.exists():
        return candidate
    return (root / file).resolve()


def read_code_window(project_root: str, file: str, line: int, span: int = 10) -> str:
    """Return a numbered code window centred on ``line`` (±``span`` lines)."""
    path = _resolve(project_root, file)
    if not path.exists():
        return f"[error] file not found: {file}"
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError:
        return f"[error] cannot decode file: {file}"
    start = max(1, line - span)
    end = min(len(lines), line + span)
    width = len(str(end))
    out = []
    for i in range(start, end + 1):
        marker = " >" if i == line else "  "
        out.append(f"{str(i).rjust(width)}{marker} {lines[i - 1]}")
    return "\n".join(out)


def get_enclosing_function(project_root: str, file: str, line: int) -> dict:
    """Return the smallest FunctionDef containing ``line``.

    On fallback (no enclosing function found) returns the whole file.
    """
    path = _resolve(project_root, file)
    if not path.exists():
        return {"error": f"file not found: {file}"}
    src = path.read_text(encoding="utf-8")
    try:
        tree = ast.parse(src)
    except SyntaxError as exc:
        return {"error": f"syntax error parsing {file}: {exc}"}

    best: tuple[int, ast.FunctionDef | ast.AsyncFunctionDef] | None = None
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            start = node.lineno
            end = getattr(node, "end_lineno", None) or start
            if start <= line <= end:
                span = end - start
                if best is None or span < best[0]:
                    best = (span, node)

    src_lines = src.splitlines()
    if best is None:
        return {
            "name": None,
            "start_line": 1,
            "end_line": len(src_lines),
            "code": src,
            "note": "no enclosing function; returning full file",
        }
    node = best[1]
    start = node.lineno
    end = getattr(node, "end_lineno", None) or start
    code_lines = src_lines[start - 1 : end]
    width = len(str(end))
    numbered = "\n".join(
        f"{str(start + i).rjust(width)}  {ln}" for i, ln in enumerate(code_lines)
    )
    return {
        "name": node.name,
        "start_line": start,
        "end_line": end,
        "code": numbered,
    }
