"""Accessibility-tree operations: describe and drive native UI elements."""

from __future__ import annotations

import time

from ..platforms.accessibility import Element
from ..security import Risk
from . import ops, vision_cache
from .choices import needs_choice
from .context import Context


def _require_backend(ctx: Context) -> None:
    if not getattr(ctx.accessibility, "available", False):
        raise RuntimeError(
            "The accessibility tree is not available on this platform yet. "
            "Use screenshot + mouse_click, or run gazegrip on Windows."
        )


def _candidates(
    ctx: Context,
    query: str,
    role: str | None,
    window: str | None,
    *,
    min_score: float = 0.6,
    max_results: int = 5,
) -> list[tuple[Element, dict]]:
    """Scored elements, with disabled duplicates removed when possible.

    A disabled control with the same name must not block the enabled one, so
    enabled elements win whenever there is at least one.
    """
    scored = ctx.accessibility.find_all(
        query=query, role=role, window=window, min_score=min_score
    )
    items: list[tuple[Element, dict]] = []
    for score, element in scored:
        entry = element.as_dict()
        entry["match_score"] = score
        items.append((element, entry))
    enabled = [(element, entry) for element, entry in items if element.enabled]
    chosen = enabled or items
    return chosen[: max(1, max_results)]


def _ambiguous(items: list[tuple[Element, dict]]) -> bool:
    return len(items) > 1


def _refuse(items: list[tuple[Element, dict]], what: str) -> dict:
    return {
        "clicked": False,
        "found": True,
        "ambiguous": True,
        "candidates": [entry for _element, entry in items],
        "hint": f"Several elements match {what}. Narrow with window= or role=, "
        "pass index=N, or set require_unique=False if any match is acceptable.",
    }


def _ask(items: list[tuple[Element, dict]], what: str, verb: str = "click") -> dict:
    return needs_choice(
        f"Several elements match {what}. Which one should I {verb}?",
        "ui",
        [entry for _element, entry in items],
    )


def _verify_text(ctx: Context, expect_text: str, timeout_s: float) -> dict:
    from .ops_wait import wait_for_text as _wait_for_text

    observed = _wait_for_text(ctx, expect_text, timeout_s=timeout_s)
    return {
        "expect_text": expect_text,
        "satisfied": bool(observed.get("satisfied")),
        "elapsed_s": observed.get("elapsed_s"),
        "attempts": observed.get("attempts"),
        "ocr_runs": observed.get("ocr_runs"),
    }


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
    min_score: float = 0.6,
    max_results: int = 5,
) -> dict:
    """Find elements by accessible name, reporting every candidate.

    ``ambiguous`` is true when more than one distinct control matches. That is
    the same rule as text and image search: look before you click. ``element``
    is the best candidate, kept for callers that only need one.
    """
    ctx.security.require(
        tool="ui_find",
        scope="read",
        risk=Risk.SAFE,
        summary=f"find element '{query}' role={role}",
        args={"query": query, "role": role, "window": window},
    )
    _require_backend(ctx)
    items = _candidates(
        ctx, query, role, window, min_score=min_score, max_results=max_results
    )
    if not items:
        return {"found": False, "ambiguous": False, "query": query, "candidates": []}
    return {
        "found": True,
        "ambiguous": _ambiguous(items),
        "query": query,
        "count": len(items),
        "element": items[0][1],
        "candidates": [entry for _element, entry in items],
    }


def ui_click(
    ctx: Context,
    query: str | None = None,
    role: str | None = None,
    window: str | None = None,
    x: int | None = None,
    y: int | None = None,
    button: str = "left",
    clicks: int = 1,
    min_score: float = 0.6,
    index: int | None = None,
    require_unique: bool = True,
    on_ambiguous: str = "refuse",
    expect_text: str | None = None,
    timeout_s: float = 10.0,
) -> dict:
    """Click an element by name, refusing when the name is not unique.

    ``require_unique`` (default on) returns the candidates instead of clicking
    an arbitrary one. ``index`` chooses a specific candidate from ``ui_find``.
    ``on_ambiguous="ask"`` returns a question with one option per candidate.
    ``expect_text`` verifies the result in the same call.
    """
    if on_ambiguous not in {"refuse", "ask"}:
        raise ValueError("on_ambiguous must be 'refuse' or 'ask'")
    ctx.security.require(
        tool="ui_click",
        scope="input",
        risk=Risk.NORMAL,
        summary=f"click element '{query}'" if query else f"click ({x}, {y})",
        args={"query": query, "role": role, "window": window, "x": x, "y": y},
    )

    if query:
        _require_backend(ctx)
        items = _candidates(ctx, query, role, window, min_score=min_score)
        if not items:
            return {
                "clicked": False,
                "found": False,
                "reason": f"no element matching '{query}'",
            }
        if index is not None:
            if not 0 <= index < len(items):
                return {
                    "clicked": False,
                    "found": True,
                    "ambiguous": _ambiguous(items),
                    "reason": f"index {index} is out of range ({len(items)} candidates)",
                    "candidates": [entry for _element, entry in items],
                }
            element = items[index][0]
        elif require_unique and _ambiguous(items):
            if on_ambiguous == "ask":
                return {"clicked": False, **_ask(items, f"'{query}'")}
            return _refuse(items, f"'{query}'")
        else:
            element = items[0][0]

        if button == "left" and clicks == 1 and ctx.accessibility.invoke(element):
            vision_cache.invalidate()
            reply = {
                "clicked": True,
                "method": "uia-invoke",
                "ambiguous": _ambiguous(items),
                "candidates": [entry for _element, entry in items],
                "element": element.as_dict(),
            }
        else:
            cx, cy = element.center
            ctx.pointer.click(cx, cy, button=button, clicks=clicks)
            vision_cache.invalidate()
            reply = {
                "clicked": True,
                "method": "mouse",
                "ambiguous": _ambiguous(items),
                "candidates": [entry for _element, entry in items],
                "element": element.as_dict(),
            }
        if expect_text:
            reply["verification"] = _verify_text(ctx, expect_text, timeout_s)
            reply["verified"] = reply["verification"]["satisfied"]
            if not reply["verified"]:
                reply["hint"] = (
                    f"Clicked, but '{expect_text}' did not appear within "
                    f"{timeout_s:g}s."
                )
        return reply

    if x is None or y is None:
        raise ValueError("provide either 'query' or both 'x' and 'y'")
    ctx.pointer.click(x, y, button=button, clicks=clicks)
    vision_cache.invalidate()
    return {"clicked": True, "method": "mouse", "at": [x, y]}


def ui_set_value(
    ctx: Context,
    query: str,
    text: str,
    role: str | None = None,
    window: str | None = None,
    min_score: float = 0.6,
    require_unique: bool = True,
    index: int | None = None,
    on_ambiguous: str = "refuse",
) -> dict:
    if on_ambiguous not in {"refuse", "ask"}:
        raise ValueError("on_ambiguous must be 'refuse' or 'ask'")
    ctx.security.require(
        tool="ui_set_value",
        scope="input",
        risk=Risk.NORMAL,
        summary=f"set value of '{query}'",
        args={"query": query, "text": text},
    )
    _require_backend(ctx)

    items = _candidates(
        ctx, query, role or "Edit", window, min_score=min_score
    )
    if not items:
        return {"updated": False, "reason": f"no edit field matching '{query}'"}
    if index is not None:
        if not 0 <= index < len(items):
            return {
                "updated": False,
                "found": True,
                "ambiguous": _ambiguous(items),
                "reason": f"index {index} is out of range ({len(items)} candidates)",
                "candidates": [entry for _element, entry in items],
            }
        element = items[index][0]
    elif require_unique and _ambiguous(items):
        if on_ambiguous == "ask":
            return {"updated": False, **_ask(items, f"'{query}'", verb="fill")}
        return {
            "updated": False,
            "found": True,
            "ambiguous": True,
            "candidates": [entry for _element, entry in items],
            "hint": "Several fields match. Narrow with window= or role=, pass index=N, "
            "or set require_unique=False to fill the best match.",
        }
    else:
        element = items[0][0]
    if ctx.accessibility.set_value(element, text):
        vision_cache.invalidate()
        return {"updated": True, "method": "uia-value", "element": element.as_dict()}

    # Fallback: focus the field, select all, then type.
    cx, cy = element.center
    ctx.pointer.click(cx, cy)
    time.sleep(0.15)
    ctx.pointer.press("ctrl+a")
    ops.type_text(ctx, text)
    return {"updated": True, "method": "keyboard", "element": element.as_dict()}
