"""Accessibility-tree operations: describe and drive native UI elements."""

from __future__ import annotations

import time

from ..security import Risk
from . import ops
from .context import Context


def _require_backend(ctx: Context) -> None:
    if not getattr(ctx.accessibility, "available", False):
        raise RuntimeError(
            "The accessibility tree is not available on this platform yet. "
            "Use screenshot + mouse_click, or run gazegrip on Windows."
        )


def ui_tree(
    ctx: Context,
    window: str | None = None,
    depth: int = 4,
    max_nodes: int = 150,
    include_text: bool = False,
) -> dict:
    ctx.security.require(
        tool="ui_tree",
        scope="read",
        risk=Risk.SAFE,
        summary=f"read accessibility tree window={window} depth={depth}",
    )
    _require_backend(ctx)
    elements = ctx.accessibility.snapshot(
        window=window, depth=depth, max_nodes=max_nodes, include_text=include_text
    )
    return {
        "window": window,
        "count": len(elements),
        "elements": [element.as_dict() for element in elements],
    }


def ui_find(
    ctx: Context,
    query: str,
    role: str | None = None,
    window: str | None = None,
) -> dict:
    ctx.security.require(
        tool="ui_find",
        scope="read",
        risk=Risk.SAFE,
        summary=f"find element '{query}' role={role}",
        args={"query": query, "role": role, "window": window},
    )
    _require_backend(ctx)
    element = ctx.accessibility.find(query=query, role=role, window=window)
    if element is None:
        return {"found": False, "query": query}
    return {"found": True, "element": element.as_dict()}


def ui_click(
    ctx: Context,
    query: str | None = None,
    role: str | None = None,
    window: str | None = None,
    x: int | None = None,
    y: int | None = None,
    button: str = "left",
    clicks: int = 1,
) -> dict:
    ctx.security.require(
        tool="ui_click",
        scope="input",
        risk=Risk.NORMAL,
        summary=f"click element '{query}'" if query else f"click ({x}, {y})",
        args={"query": query, "role": role, "window": window, "x": x, "y": y},
    )

    if query:
        _require_backend(ctx)
        element = ctx.accessibility.find(query=query, role=role, window=window)
        if element is None:
            return {"clicked": False, "reason": f"no element matching '{query}'"}

        if button == "left" and clicks == 1 and ctx.accessibility.invoke(element):
            return {
                "clicked": True,
                "method": "uia-invoke",
                "element": element.as_dict(),
            }

        cx, cy = element.center
        ctx.pointer.click(cx, cy, button=button, clicks=clicks)
        return {"clicked": True, "method": "mouse", "element": element.as_dict()}

    if x is None or y is None:
        raise ValueError("provide either 'query' or both 'x' and 'y'")
    ctx.pointer.click(x, y, button=button, clicks=clicks)
    return {"clicked": True, "method": "mouse", "at": [x, y]}


def ui_set_value(
    ctx: Context,
    query: str,
    text: str,
    role: str | None = None,
    window: str | None = None,
) -> dict:
    ctx.security.require(
        tool="ui_set_value",
        scope="input",
        risk=Risk.NORMAL,
        summary=f"set value of '{query}'",
        args={"query": query, "text": text},
    )
    _require_backend(ctx)

    element = ctx.accessibility.find(query=query, role=role or "Edit", window=window)
    if element is None:
        return {"updated": False, "reason": f"no edit field matching '{query}'"}

    if ctx.accessibility.set_value(element, text):
        return {"updated": True, "method": "uia-value", "element": element.as_dict()}

    # Fallback: focus the field, select all, then type.
    cx, cy = element.center
    ctx.pointer.click(cx, cy)
    time.sleep(0.15)
    ctx.pointer.press("ctrl+a")
    ops.type_text(ctx, text)
    return {"updated": True, "method": "keyboard", "element": element.as_dict()}
