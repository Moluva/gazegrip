"""Validate the exact MCP server entry stored in the OpenCode config.

Reads ~/.config/opencode/opencode.jsonc, spawns the configured command, and
performs a real MCP handshake — so a typo in the config fails here, not later.

Usage:  uv run python scripts/check_opencode_config.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import anyio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

CONFIG = Path.home() / ".config" / "opencode" / "opencode.jsonc"


def load_config() -> dict:
    text = CONFIG.read_text(encoding="utf-8")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # tolerate // comments and trailing commas
        text = re.sub(r"(?m)^\s*//.*$", "", text)
        text = re.sub(r",(\s*[}\]])", r"\1", text)
        return json.loads(text)


async def main() -> int:
    config = load_config()
    entry = config["mcp"]["servers"]["gazegrip"]
    command = entry["command"]
    print(f"command: {command[0]} {' '.join(command[1:])}")

    params = StdioServerParameters(
        command=command[0],
        args=command[1:],
        env=entry.get("environment"),
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            names = sorted(tool.name for tool in tools.tools)
            print(f"[ok] handshake, {len(names)} tools")
            print(f"     {', '.join(names)}")

            result = await session.call_tool("screen_info", {})
            payload = json.loads(result.content[0].text)
            print(f"[ok] screen_info -> {payload['platform']}, cursor {payload['cursor']}")
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    raise SystemExit(anyio.run(main))
