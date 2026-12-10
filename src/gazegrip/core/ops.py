"""The actual capabilities, independent of any protocol.

The MCP adapter and the CLI both call into these functions, so adding an HTTP /
OpenAPI adapter later needs no changes here.
"""

from __future__ import annotations

import subprocess
import sys
import time
from dataclasses import replace
from pathlib import Path

from ..platforms.base import Capture
from ..security import Risk
from . import vision_cache
from .context import Context


def parse_region(region: str | None) -> tuple[int, int, int, int] | None:
    if region is None:
        return None
    cleaned = region.replace(" ", "")
    if not cleaned:
        return None
    parts = cleaned.split(",")
    if len(parts) != 4:
        raise ValueError("region must be 'x,y,width,height'")
    try:
        return tuple(int(part) for part in parts)  # type: ignore[return-value]
    except ValueError as exc:
        raise ValueError("region values must be integers") from exc


def _truncate(text: str, limit: int) -> tuple[str, bool]:
    if len(text) <= limit:
        return text, False
    return text[:limit], True


# --------------------------------------------------------------------------
# perception
# --------------------------------------------------------------------------
def screen_info(ctx: Context) -> dict:
    ctx.security.require(
        tool="screen_info",
        scope="read",
        risk=Risk.SAFE,
        summary="read display layout and cursor position",
    )
    displays = ctx.screen.displays()
    x, y = ctx.pointer.position()
    return {
        "platform": sys.platform,
        "displays": [display.as_dict() for display in displays],
        "cursor": {"x": x, "y": y},
        "conventions": {
            "monitor_0": "virtual desktop spanning every display",
            "monitor_n": "single display, see the 'displays' list",
            "coordinates": "absolute virtual-desktop pixels (top-left origin)",
        },
    }


def _find_window(ctx: Context, query: str):
    needle = query.casefold()
    return next(
        (
            window
            for window in ctx.windows.list()
            if needle in window.title.casefold() or needle in window.process.casefold()
        ),
        None,
    )


def _annotated_capture(
    ctx: Context,
    *,
    monitor: int,
    region: str | None,
    max_width: int | None,
    mime: str,
    mark: str,
    mark_window: str | None,
) -> Capture:
    from ..vision import annotate as annotate_mod
    from ..vision import decode_image, encode_image, recognize

    native = ctx.screen.capture(
        monitor=monitor,
        region=parse_region(region),
        max_width=0,
        mime="image/png",
    )
    image = decode_image(native.data)
    origin = (native.left, native.top)

    blocks = None
    elements = None
    engine = None

    if mark == "ui":
        if not getattr(ctx.accessibility, "available", False):
            raise RuntimeError(
                "mark='ui' needs an accessibility backend (Windows only for now). "
                "Use mark='ocr' instead."
            )
        elements = ctx.accessibility.snapshot(
            window=mark_window, depth=5, max_nodes=200
        )
    elif mark == "auto":
        if getattr(ctx.accessibility, "available", False):
            try:
                elements = ctx.accessibility.snapshot(
                    window=mark_window, depth=5, max_nodes=200
                )
            except Exception:
                elements = None
        if not elements:
            blocks, engine = recognize(image, origin=origin)
    elif mark == "ocr":
        blocks, engine = recognize(image, origin=origin)
    else:
        raise ValueError("mark must be one of: none, ocr, ui, auto")

    window = _find_window(ctx, mark_window) if mark_window else None

    if blocks is not None:
        caption = f"gazegrip · OCR ({engine}) · {len(blocks)} blocks"
    elif elements is not None:
        caption = f"gazegrip · UI tree · {len(elements)} elements"
    else:
        caption = "gazegrip · nothing to mark"

    canvas = annotate_mod.annotate(
        image,
        origin=origin,
        blocks=blocks,
        elements=elements,
        window=window,
        caption=caption,
    )
    data, scale = encode_image(canvas, mime=mime, max_width=max_width)
    height, width = canvas.shape[:2]
    if max_width and width > max_width:
        width = int(max_width)
        height = max(1, round(height * scale))

    return Capture(
        data=data,
        mime=mime,
        width=width,
        height=height,
        left=native.left,
        top=native.top,
        scale=scale,
    )


def screenshot(
    ctx: Context,
    monitor: int = 0,
    region: str | None = None,
    max_width: int | None = None,
    image_format: str = "png",
    mark: str | None = None,
    mark_window: str | None = None,
    save: str | None = None,
) -> Capture:
    """Capture the screen, optionally with numbered OCR/UI boxes and a file copy."""
    ctx.security.require(
        tool="screenshot",
        scope="read",
        risk=Risk.SAFE,
        summary=f"capture monitor={monitor} region={region} mark={mark}",
    )
    mime = "image/jpeg" if image_format.lower() in {"jpg", "jpeg"} else "image/png"
    mark_name = (mark or "none").strip().lower()

    if mark_name in {"none", ""}:
        capture = ctx.screen.capture(
            monitor=monitor,
            region=parse_region(region),
            max_width=max_width,
            mime=mime,
        )
    else:
        capture = _annotated_capture(
            ctx,
            monitor=monitor,
            region=region,
            max_width=max_width,
            mime=mime,
            mark=mark_name,
            mark_window=mark_window,
        )

    if save:
        path = Path(save).expanduser()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(capture.data)
        capture = replace(capture, saved=str(path))

    return capture


def window_list(ctx: Context) -> dict:
    ctx.security.require(
        tool="window_list",
        scope="read",
        risk=Risk.SAFE,
        summary="list open windows",
    )
    windows = ctx.windows.list()
    return {"count": len(windows), "windows": [w.as_dict() for w in windows]}


def clipboard_read(ctx: Context) -> dict:
    ctx.security.require(
        tool="clipboard_read",
        scope="read",
        risk=Risk.SAFE,
        summary="read the clipboard",
    )
    text = ctx.clipboard.read()
    value, truncated = _truncate(text, ctx.config.max_output_chars)
    return {"text": value, "length": len(text), "truncated": truncated}


def audit_tail(ctx: Context, limit: int = 20) -> dict:
    ctx.security.require(
        tool="audit_tail",
        scope="read",
        risk=Risk.SAFE,
        summary="read recent audit entries",
    )
    return {"entries": ctx.audit.tail(limit)}


# --------------------------------------------------------------------------
# action
# --------------------------------------------------------------------------
def cursor_position(ctx: Context) -> dict:
    ctx.security.require(
        tool="cursor_position",
        scope="read",
        risk=Risk.SAFE,
        summary="read cursor position",
    )
    x, y = ctx.pointer.position()
    return {"x": x, "y": y}


def mouse_move(ctx: Context, x: int, y: int, duration_ms: int = 0) -> dict:
    ctx.security.require(
        tool="mouse_move",
        scope="input",
        risk=Risk.NORMAL,
        summary=f"move cursor to ({x}, {y})",
        args={"x": x, "y": y},
    )
    ctx.pointer.move(x, y, duration_ms=duration_ms)
    vision_cache.invalidate()
    return {"x": x, "y": y}


def mouse_click(
    ctx: Context,
    x: int | None = None,
    y: int | None = None,
    button: str = "left",
    clicks: int = 1,
    interval_ms: int = 120,
) -> dict:
    ctx.security.require(
        tool="mouse_click",
        scope="input",
        risk=Risk.NORMAL,
        summary=f"{button} click x{clicks} at ({x}, {y})",
        args={"x": x, "y": y, "button": button, "clicks": clicks},
    )
    ctx.pointer.click(x, y, button=button, clicks=clicks, interval_ms=interval_ms)
    vision_cache.invalidate()
    return {"x": x, "y": y, "button": button, "clicks": clicks}


def mouse_drag(
    ctx: Context,
    from_x: int,
    from_y: int,
    to_x: int,
    to_y: int,
    button: str = "left",
    duration_ms: int = 400,
) -> dict:
    ctx.security.require(
        tool="mouse_drag",
        scope="input",
        risk=Risk.NORMAL,
        summary=f"drag ({from_x},{from_y}) -> ({to_x},{to_y})",
        args={"from_x": from_x, "from_y": from_y, "to_x": to_x, "to_y": to_y},
    )
    ctx.pointer.drag(
        from_x, from_y, to_x, to_y, button=button, duration_ms=duration_ms
    )
    vision_cache.invalidate()
    return {"from": [from_x, from_y], "to": [to_x, to_y]}


def mouse_scroll(
    ctx: Context,
    dx: int = 0,
    dy: int = -3,
    x: int | None = None,
    y: int | None = None,
) -> dict:
    ctx.security.require(
        tool="mouse_scroll",
        scope="input",
        risk=Risk.NORMAL,
        summary=f"scroll dx={dx} dy={dy}",
        args={"dx": dx, "dy": dy},
    )
    ctx.pointer.scroll(dx, dy, x=x, y=y)
    vision_cache.invalidate()
    return {"dx": dx, "dy": dy}


def _is_ascii_typable(text: str) -> bool:
    return all(32 <= ord(char) < 127 or char in "\n\t" for char in text)


def type_text(
    ctx: Context, text: str, method: str = "auto", interval_ms: int = 0
) -> dict:
    ctx.security.require(
        tool="type_text",
        scope="input",
        risk=Risk.NORMAL,
        summary=f"type {len(text)} character(s)",
        args={"text": text},
    )

    used = method.lower()
    if used not in {"auto", "type", "paste"}:
        raise ValueError("method must be one of: auto, type, paste")
    if used == "auto":
        used = "type" if _is_ascii_typable(text) else "paste"

    if used == "type":
        ctx.pointer.type(text, interval_ms=interval_ms)
        vision_cache.invalidate()
        return {"typed": len(text), "method": "type"}

    # Clipboard paste is the reliable path for non-ASCII / emoji input.
    previous = ctx.clipboard.read()
    ctx.clipboard.write(text)
    time.sleep(0.05)
    combo = "cmd+v" if sys.platform == "darwin" else "ctrl+v"
    try:
        ctx.pointer.press(combo)
    finally:
        ctx.clipboard.write(previous)
    vision_cache.invalidate()
    return {"typed": len(text), "method": "paste"}


def key_press(ctx: Context, combo: str) -> dict:
    ctx.security.require(
        tool="key_press",
        scope="input",
        risk=Risk.NORMAL,
        summary=f"press {combo}",
        args={"combo": combo},
    )
    ctx.pointer.press(combo)
    vision_cache.invalidate()
    return {"combo": combo}


def clipboard_write(ctx: Context, text: str) -> dict:
    ctx.security.require(
        tool="clipboard_write",
        scope="input",
        risk=Risk.NORMAL,
        summary=f"write {len(text)} char(s) to clipboard",
        args={"text": text},
    )
    ctx.clipboard.write(text)
    return {"length": len(text)}


def window_focus(ctx: Context, query: str) -> dict:
    ctx.security.require(
        tool="window_focus",
        scope="input",
        risk=Risk.NORMAL,
        summary=f"focus window matching '{query}'",
        args={"query": query},
    )
    match = ctx.windows.focus(query)
    vision_cache.invalidate()
    if match is None:
        return {"found": False, "query": query}
    return {"found": True, "window": match.as_dict()}


# --------------------------------------------------------------------------
# high risk
# --------------------------------------------------------------------------
def shell_exec(
    ctx: Context,
    command: str,
    timeout_s: float = 30.0,
    cwd: str | None = None,
) -> dict:
    ctx.security.require(
        tool="shell_exec",
        scope="system",
        risk=Risk.RISKY,
        summary=f"run command: {command[:160]}",
        args={"command": command, "cwd": cwd},
    )

    allowlist = ctx.config.shell_allowlist
    if allowlist:
        first = command.strip().split()[0] if command.strip() else ""
        if not any(first.startswith(prefix) for prefix in allowlist):
            raise PermissionError(
                f"Command '{first}' is not in GAZEGRIP_SHELL_ALLOWLIST "
                f"({', '.join(allowlist)})."
            )

    try:
        completed = subprocess.run(
            command,
            shell=True,
            cwd=cwd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_s,
        )
    except subprocess.TimeoutExpired:
        return {"exit_code": None, "timeout": True, "stdout": "", "stderr": "timed out"}

    limit = ctx.config.max_output_chars
    stdout, out_cut = _truncate(completed.stdout or "", limit)
    stderr, err_cut = _truncate(completed.stderr or "", limit)
    return {
        "exit_code": completed.returncode,
        "stdout": stdout,
        "stderr": stderr,
        "truncated": out_cut or err_cut,
    }


def wait(_ctx: Context, seconds: float = 1.0) -> dict:
    if seconds < 0 or seconds > 300:
        raise ValueError("seconds must be between 0 and 300")
    time.sleep(seconds)
    return {"waited": seconds}
