"""
MCP client wrapper.

Two modes:
  - HTTP (preferred for the triage pipeline): set ``AITRIAGE_MCP_URL`` to a
    running server (e.g. ``http://127.0.0.1:8765/mcp``) and the client will
    connect over streamable-http. This keeps the server alive across runs and
    avoids Python subprocess startup on every tool call.
  - stdio (fallback): spawns ``python -m aitriage.mcp.server`` per session.

Callers should open the returned client as an async context manager so the
session stays live while the ReAct agent uses the tools.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from langchain_mcp_adapters.client import MultiServerMCPClient


def _server_spec(project_root: str) -> dict:
    url = os.environ.get("AITRIAGE_MCP_URL")
    if url:
        return {
            "aitriage": {
                "transport": "streamable_http",
                "url": url,
            }
        }
    env = {**os.environ, "AITRIAGE_PROJECT_ROOT": str(Path(project_root).resolve())}
    return {
        "aitriage": {
            "transport": "stdio",
            "command": sys.executable,
            "args": ["-m", "aitriage.mcp.server"],
            "env": env,
        }
    }


def build_client(project_root: str) -> MultiServerMCPClient:
    """Return an MCP client configured from the environment.

    The caller is responsible for keeping a session alive (via
    ``async with build_client(...).session(...) as session:`` or by holding
    the returned tools inside an event loop where the client remains
    reachable).
    """
    return MultiServerMCPClient(_server_spec(project_root))
