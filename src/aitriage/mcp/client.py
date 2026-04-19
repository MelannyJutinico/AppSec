"""
MCP client wrapper: spawns the local stdio server and returns
LangChain-compatible BaseTool instances.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from langchain_core.tools import BaseTool
from langchain_mcp_adapters.client import MultiServerMCPClient


def _server_spec(project_root: str) -> dict:
    env = {**os.environ, "AITRIAGE_PROJECT_ROOT": str(Path(project_root).resolve())}
    return {
        "aitriage": {
            "transport": "stdio",
            "command": sys.executable,
            "args": ["-m", "aitriage.mcp.server"],
            "env": env,
        }
    }


async def get_tools(project_root: str) -> list[BaseTool]:
    """Fetch tools exposed by the local MCP server. Caller manages lifecycle."""
    client = MultiServerMCPClient(_server_spec(project_root))
    return await client.get_tools()
