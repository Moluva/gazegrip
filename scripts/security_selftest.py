"""Verify the permission gate and a harmless input action over MCP."""

from __future__ import annotations

import json
import sys

import anyio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER = StdioServerParameters(
    command=sys.executable,
    args=["-m", "gazegrip", "serve"],
    # system is intentionally NOT enabled, approval is set to deny.
    env={"GAZEGRIP_SCOPES": "read,input", "GAZEGRIP_APPROVAL": "deny", "GAZEGRIP_AUDIT": "0"},
)


def _json(result) -> dict:
    for item in result.content:
        if getattr(item, "type", None) == "text":
            try:
                return json.loads(item.text)
            except json.JSONDecodeError:
                pass
    return {}


async def main() -> int:
    failures = 0
    async with stdio_client(SERVER) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            here = _json(await session.call_tool("cursor_position", {}))
            move = _json(
                await session.call_tool(
                    "mouse_move", {"x": here["x"], "y": here["y"]}
                )
            )
            print(f"[{'ok' if move.get('ok') else 'FAIL'}] mouse_move (no-op) -> {move}")

            shell = _json(
                await session.call_tool("shell_exec", {"command": "echo should-not-run"})
            )
            denied = shell.get("ok") is False and shell.get("kind") == "denied"
            print(f"[{'ok' if denied else 'FAIL'}] shell_exec denied -> {shell}")
            failures += 0 if denied else 1

    return failures


if __name__ == "__main__":
    raise SystemExit(anyio.run(main))
