"""
MCP server exposing aitriage's 4 tools over stdio.

Launch:
    python -m aitriage.mcp.server          # direct
    aitriage mcp-serve                      # via CLI

The project root is taken from ``AITRIAGE_PROJECT_ROOT`` (set by the client
at spawn time). Defaults to CWD.
"""
from __future__ import annotations

import json
import os

from mcp.server.fastmcp import FastMCP

from aitriage.tools import (
    get_enclosing_function as _get_enclosing_function,
)
from aitriage.tools import (
    grep_project as _grep_project,
)
from aitriage.tools import (
    owasp_search as _owasp_search,
)
from aitriage.tools import (
    read_code_window as _read_code_window,
)

mcp = FastMCP("aitriage")


def _project_root() -> str:
    return os.environ.get("AITRIAGE_PROJECT_ROOT", os.getcwd())


@mcp.tool()
def read_code_window(file: str, line: int, span: int = 10) -> str:
    """Return a numbered code window centred on `line` (±span lines) from `file`."""
    return _read_code_window(_project_root(), file, line, span)


@mcp.tool()
def get_enclosing_function(file: str, line: int) -> str:
    """Return the smallest enclosing FunctionDef (name, bounds, numbered code) at `line`."""
    return json.dumps(_get_enclosing_function(_project_root(), file, line), indent=2)


@mcp.tool()
def grep_project(pattern: str, glob: str = "*.py") -> str:
    """Search project files matching `glob` for `pattern`. Returns up to 200 hits."""
    return json.dumps(_grep_project(_project_root(), pattern, glob), indent=2)


@mcp.tool()
def owasp_search(query: str, vuln_type: str = "", k: int = 4) -> str:
    """Retrieve up to `k` OWASP/CWE knowledge chunks for `query` (optionally filtered by `vuln_type`)."""
    vt = vuln_type or None
    return json.dumps(_owasp_search(query=query, vuln_type=vt, k=k), indent=2)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
