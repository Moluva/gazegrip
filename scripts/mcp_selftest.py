"""Connect to the gazegrip MCP server exactly like a real client would.

Usage:  uv run python scripts/mcp_selftest.py
"""

from __future__ import annotations

import base64
import json
import sys

import anyio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER = StdioServerParameters(
    command=sys.executable,
    args=["-m", "gazegrip", "serve"],
    env={"GAZEGRIP_SCOPES": "read,input", "GAZEGRIP_APPROVAL": "deny"},
)


def _summarize(result) -> str:
    parts = []
    for item in result.content:
        kind = getattr(item, "type", "?")
        if kind == "text":
            try:
                payload = json.loads(item.text)
                keys = ", ".join(list(payload)[:8])
                parts.append(f"text({keys})")
            except json.JSONDecodeError:
                parts.append(f"text({item.text[:60]!r})")
        elif kind == "image":
            raw = base64.b64decode(item.data)
            parts.append(f"image({item.mimeType}, {len(raw)} bytes)")
        else:
            parts.append(kind)
    return " | ".join(parts)


async def main() -> int:
    async with stdio_client(SERVER) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            names = sorted(tool.name for tool in tools.tools)
            print(f"[ok] {len(names)} tools: {', '.join(names)}")

            for name, arguments in (
                ("capabilities", {}),
                ("screen_info", {}),
                ("window_list", {}),
                ("screenshot", {"max_width": 800}),
                ("cursor_position", {}),
                ("ui_tree", {"window": "Dosya Gezgini", "max_nodes": 10}),
                ("ui_find", {"query": "geri", "window": "Dosya Gezgini"}),
                ("find_text", {"text": "gazegrip", "min_score": 0.5}),
            ):
                result = await session.call_tool(name, arguments)
                print(f"[ok] {name:16s} -> {_summarize(result)}")

            shot = await session.call_tool(
                "screenshot", {"max_width": 800, "include_image": False}
            )
            assert not any(item.type == "image" for item in shot.content)
            print("[ok] screenshot(include_image=false) -> text only, no image tokens")

            text = await session.call_tool("ocr", {"compact": True, "max_blocks": 5})
            payload = json.loads(text.content[0].text)
            assert "lines" in payload and "blocks" not in payload
            print(f"[ok] ocr(compact=true) -> {payload['returned']} lines")

            asked = await session.call_tool(
                "ask_user", {"question": "Which one?", "options": ["a", "b"]}
            )
            payload = json.loads(asked.content[0].text)
            print(f"[ok] ask_user           -> kind={payload.get('kind')}")

    print("[ok] MCP round-trip finished")
    return 0


if __name__ == "__main__":
    raise SystemExit(anyio.run(main))
