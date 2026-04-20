"""
MCP server exposing aitriage's 4 tools.

Two transports:
  - stdio (default) — spawned as a subprocess by MCP clients (e.g. Claude Code).
  - streamable-http — long-lived server that multiple clients can connect to.

Launch:
    python -m aitriage.mcp.server                # stdio
    python -m aitriage.mcp.server --http 8765    # streamable-http on :8765
    aitriage mcp-serve                            # stdio via CLI
    aitriage mcp-serve --http 8765                # HTTP via CLI

The project root is taken from ``AITRIAGE_PROJECT_ROOT`` (set by the stdio
client at spawn time) or defaults to CWD. For HTTP usage, set the env var
before starting the server so tool calls resolve files against your project.
"""
from __future__ import annotations

import argparse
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


def main(transport: str = "stdio", port: int = 8765) -> None:
    """Run the server. ``transport`` is 'stdio' or 'streamable-http'."""
    if transport == "stdio":
        mcp.run()
    elif transport == "streamable-http":
        mcp.settings.host = "127.0.0.1"
        mcp.settings.port = port
        mcp.run(transport="streamable-http")
    else:
        raise ValueError(f"Unknown transport: {transport!r}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="aitriage MCP server")
    parser.add_argument(
        "--http",
        type=int,
        metavar="PORT",
        help="Run over streamable-http on the given port instead of stdio.",
    )
    args = parser.parse_args()
    if args.http:
        main(transport="streamable-http", port=args.http)
    else:
        main(transport="stdio")
