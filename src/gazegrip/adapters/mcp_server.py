"""MCP adapter: exposes the core operations as MCP tools.

Works with any MCP client (Cline / Roo / Cursor / Claude Desktop / OpenCode ...)
over stdio, or over streamable HTTP with ``gazegrip serve --http 8000``.
"""

from __future__ import annotations

import base64
import json

from mcp.server.fastmcp import Context, FastMCP
from mcp.types import ImageContent, TextContent

from ..core import ops, ops_ui, ops_vision, ops_wait, vision_cache
from ..core.context import Context as GazeContext
from ..security import ApprovalRequired, SecurityError
from ..vision import engine_report
from .ask import ask_choice

INSTRUCTIONS = """\
You are connected to gazegrip, a bridge that lets you see and control the local
computer. Work in a loop: look, act, verify — with the cheapest tool that
answers the question.

**Spend perception, not turns.** A screenshot is an image the caller pays for on
every later message; text is nearly free. Every extra round trip costs latency.
- Read text, not pixels, when you only need a label or a position: `find_text`,
  `pick_text`, `ocr(region=...)`, `ui_find`. They return coordinates with no
  image.
- Take a screenshot only when the layout is unknown, after a large visual
  change, or as proof — not before and after every action. Pass `region=` and
  `max_width=800..1024`: a full-screen image costs roughly width*height/750
  tokens.
- `screenshot(save="...", include_image=false)` writes proof for a human
  without sending the image to you.
- `ocr(compact=true)` returns "text@x,y" lines instead of full blocks.
- One call per intent: `click_text(context=...)` already locates and clicks.
  Do not chain find -> screenshot -> click -> screenshot.
- `click_text` / `click_image` / `ui_click` accept `expect_text=...`: the call
  waits for the result and reports `verified: true|false`, so no follow-up
  screenshot is needed.
- Never sleep "just in case": `wait_for_text` / `wait_for_image` /
  `wait_for_window` return on the first satisfied check; `wait_until_stable`
  returns once a panel stops animating.
- Repeated reads within a second reuse the last capture and OCR pass
  (`cached: true`); any input action invalidates it.
- Repeated work belongs in a scenario file (`gazegrip run file.json`): one
  process, no model round trips between steps.

**Never act on an ambiguous target.** Two controls can share one label in any
app: two slash commands from different bots, two "Save" buttons, a menu item
and a toolbar button, a repeated icon. Locating and clicking are separate
decisions:
- `pick_text` (OCR), `find_image` (icons) and `ui_find` (accessibility) list
  every candidate and set `ambiguous: true` when more than one distinct target
  matches.
- Narrow with `context` (a word on the same visual row), `region`, `window` or
  `role`; `index` chooses one candidate deliberately.
- `click_text`, `click_image`, `ui_click` and `ui_set_value` default to
  `require_unique=true` and refuse with the candidate list rather than guess.
- **If a human is present, ask instead of guessing.** A refusal with
  `kind: "needs_choice"` already carries `question` and `options`: re-call the
  same tool with `on_ambiguous="ask"`, or call `ask_user` with them. Clients
  that support elicitation show the options natively; otherwise ask the user in
  your own chat UI and retry with `index=<n>`. Use `require_unique=false` only
  when any match is genuinely acceptable.
- In an autonomous run with nobody to ask, report the candidates and stop.
- Prefer targets that are unique by construction: a keyboard shortcut, a
  type-to-filter box, or an accessibility name.

Prefer, in this order:
1. `window_focus` + `key_press` (keyboard shortcuts are the most reliable).
2. `ui_tree` / `ui_find` / `ui_click` / `ui_set_value` — target elements by name
   through the OS accessibility tree; no coordinate guessing (Windows).
3. `find_text` / `pick_text` / `click_text` — OCR when the element has no
   accessibility name.
4. `find_image` / `click_image` — template matching for icons and canvas UIs.
5. `mouse_click` at raw coordinates — last resort.

Coordinate rules:
- All coordinates are absolute virtual-desktop pixels, origin at the top-left of
  the primary display. Negative values are valid on multi-monitor setups.
- `monitor=0` captures every display, `monitor=1..n` captures one display.
- A capture may be downscaled. The response includes `left`, `top`, `width`,
  `height` and `scale`. Convert a pixel measured on the returned image with:
      screen_x = left + image_x / scale
      screen_y = top  + image_y / scale
- Elements from `ui_tree` and `find_text` already carry absolute `center`
  coordinates, so no scaling is needed for them.

Risky actions (shell commands, file writes) may require the user's approval and
can be refused. If a tool returns `kind: "approval_required"` or
`kind: "denied"`, do not retry blindly: explain the situation to the user.
"""


def _wait_reply(result: dict, hint: str) -> dict:
    """A timed-out wait is a failed call, not a silent success."""
    if result.get("satisfied"):
        return {"ok": True, **result}
    return {"ok": False, "kind": "timeout", "hint": hint, **result}


def _fail(exc: Exception) -> dict:
    if isinstance(exc, ApprovalRequired):
        return {
            "ok": False,
            "kind": "approval_required",
            "tool": exc.tool,
            "error": str(exc),
            "hint": "Ask the user to approve this action, then retry.",
        }
    if isinstance(exc, SecurityError):
        return {"ok": False, "kind": "denied", "error": str(exc)}
    if isinstance(exc, PermissionError):
        return {"ok": False, "kind": "denied", "error": str(exc)}
    return {"ok": False, "kind": "error", "error": f"{type(exc).__name__}: {exc}"}


async def _ask_and_retry(
    mcp_ctx: Context | None,
    result: dict,
    on_ambiguous: str,
    retry,
) -> dict:
    """When a caller asked to be asked, turn ``needs_choice`` into a real click.

    ``retry(index)`` re-runs the original action with the chosen candidate.
    If the client cannot show a question, the payload is returned unchanged
    (plus the reason) so the agent can ask in its own UI.
    """
    if on_ambiguous != "ask" or result.get("kind") != "needs_choice":
        return result

    answer = await ask_choice(
        mcp_ctx, result.get("question", "Which one?"), result.get("options") or []
    )
    index = answer.get("index")
    if answer.get("ok") and isinstance(index, int):
        retried = dict(retry(index))
        retried["answered"] = {"choice": answer.get("choice"), "index": index}
        return retried

    payload = dict(result)
    payload["asked"] = answer
    return payload


def create_server(
    ctx: GazeContext,
    *,
    host: str = "127.0.0.1",
    port: int = 8000,
) -> FastMCP:
    mcp = FastMCP("gazegrip", instructions=INSTRUCTIONS)
    try:  # settings exist on FastMCP >= 1.2
        mcp.settings.host = host
        mcp.settings.port = port
        mcp.settings.log_level = "WARNING"
    except Exception:
        pass

    # ------------------------------------------------------------------ meta
    @mcp.tool()
    def capabilities() -> dict:
        """What this gazegrip instance is allowed to do, plus platform info.

        Call this first if you are unsure whether a capability (e.g. shell,
        file access) is enabled.
        """
        return {
            "ok": True,
            "config": ctx.config.describe(),
            "ocr": engine_report(),
            "cache": vision_cache.describe(),
            "scopes_help": {
                "read": "screenshots, window list, clipboard read",
                "input": "mouse, keyboard, clipboard write, window focus",
                "system": "shell commands (always needs approval)",
                "files": "file reads/writes (reserved)",
            },
        }

    # ------------------------------------------------------------- perception
    @mcp.tool()
    def screen_info() -> dict:
        """List displays, their pixel bounds, and the current cursor position."""
        try:
            return {"ok": True, **ops.screen_info(ctx)}
        except Exception as exc:
            return _fail(exc)

    @mcp.tool()
    def screenshot(
        monitor: int = 0,
        region: str | None = None,
        max_width: int | None = None,
        image_format: str = "png",
        mark: str | None = None,
        mark_window: str | None = None,
        save: str | None = None,
        include_image: bool = True,
    ) -> list:
        """Capture the screen and return it as an image.

        monitor: 0 = all displays, 1..n = a single display (see screen_info).
        region:  optional "x,y,width,height" in absolute pixels, overrides monitor.
        max_width: downscale so the wider edge is at most this many pixels
                   (default from config, 1920). Smaller = cheaper for the model.
        image_format: "png" (lossless) or "jpeg" (smaller).
        mark: "ocr" draws numbered OCR boxes, "ui" draws accessibility elements,
              "auto" tries the UI tree then OCR. Omit for a plain screenshot.
        mark_window: window to read when mark="ui" (default: focused window).
        save: write the returned image to this path (handy for humans).
        include_image: set false to return only metadata. With save=... this
                   writes proof for a human without spending image tokens; the
                   image is never sent to the model.

        Returns the image plus a JSON block with left/top/width/height/scale.
        Prefer `find_text`/`ui_find`/`ocr` when you only need a label: an image
        costs roughly width*height/750 tokens on every later message.
        """
        try:
            capture = ops.screenshot(
                ctx,
                monitor=monitor,
                region=region,
                max_width=max_width,
                image_format=image_format,
                mark=mark,
                mark_window=mark_window,
                save=save,
            )
        except Exception as exc:
            return [TextContent(type="text", text=json.dumps(_fail(exc)))]
        meta = {"ok": True, **capture.meta()}
        if not include_image:
            meta["image_omitted"] = True
            if not save:
                meta["hint"] = (
                    "No image was returned and no save= path was given, so the "
                    "capture was discarded. Pass save=... to keep it for a human."
                )
            return [
                TextContent(type="text", text=json.dumps(meta, ensure_ascii=False))
            ]
        return [
            ImageContent(
                type="image",
                data=base64.b64encode(capture.data).decode("ascii"),
                mimeType=capture.mime,
            ),
            TextContent(
                type="text",
                text=json.dumps({"ok": True, **capture.meta()}, ensure_ascii=False),
            ),
        ]

    @mcp.tool()
    def window_list() -> dict:
        """List visible top-level windows (title, process, bounds, focused)."""
        try:
            return {"ok": True, **ops.window_list(ctx)}
        except Exception as exc:
            return _fail(exc)

    @mcp.tool()
    def cursor_position() -> dict:
        """Return the current mouse cursor position in absolute pixels."""
        try:
            return {"ok": True, **ops.cursor_position(ctx)}
        except Exception as exc:
            return _fail(exc)

    @mcp.tool()
    def clipboard_read() -> dict:
        """Read the clipboard as text."""
        try:
            return {"ok": True, **ops.clipboard_read(ctx)}
        except Exception as exc:
            return _fail(exc)

    @mcp.tool()
    def audit_tail(limit: int = 20) -> dict:
        """Return the most recent entries of the local audit log."""
        try:
            return {"ok": True, **ops.audit_tail(ctx, limit=limit)}
        except Exception as exc:
            return _fail(exc)

    @mcp.tool()
    async def ask_user(
        question: str,
        options: list[str] | None = None,
        allow_free_text: bool = True,
        mcp_ctx: Context | None = None,
    ) -> dict:
        """Ask the human a question and wait for the answer.

        options: up to 9 choices; clients with elicitation show them as a list.
        Use it when a locator returned `kind: "needs_choice"`: pass its
        `question` and `options`, then retry the action with `index=<n>`.
        Returns {"ok": true, "choice": ..., "index": 0-based or null}. If the
        client cannot show a question, returns kind="unsupported" with the same
        options so you can ask in your own chat UI.
        """
        try:
            return await ask_choice(
                mcp_ctx, question, options, allow_free_text=allow_free_text
            )
        except Exception as exc:
            return _fail(exc)

    # ---------------------------------------------------------------- pointer
    @mcp.tool()
    def mouse_move(x: int, y: int, duration_ms: int = 0) -> dict:
        """Move the cursor to absolute pixel (x, y). duration_ms animates the move."""
        try:
            return {"ok": True, **ops.mouse_move(ctx, x, y, duration_ms=duration_ms)}
        except Exception as exc:
            return _fail(exc)

    @mcp.tool()
    def mouse_click(
        x: int | None = None,
        y: int | None = None,
        button: str = "left",
        clicks: int = 1,
        interval_ms: int = 120,
    ) -> dict:
        """Click at absolute pixel (x, y). Omit x/y to click at the current position.

        button: "left", "right" or "middle". clicks: 2 for a double click.
        """
        try:
            return {
                "ok": True,
                **ops.mouse_click(
                    ctx, x, y, button=button, clicks=clicks, interval_ms=interval_ms
                ),
            }
        except Exception as exc:
            return _fail(exc)

    @mcp.tool()
    def mouse_drag(
        from_x: int,
        from_y: int,
        to_x: int,
        to_y: int,
        button: str = "left",
        duration_ms: int = 400,
    ) -> dict:
        """Press at (from_x, from_y), move to (to_x, to_y) and release."""
        try:
            return {
                "ok": True,
                **ops.mouse_drag(
                    ctx, from_x, from_y, to_x, to_y, button=button, duration_ms=duration_ms
                ),
            }
        except Exception as exc:
            return _fail(exc)

    @mcp.tool()
    def mouse_scroll(
        dx: int = 0, dy: int = -3, x: int | None = None, y: int | None = None
    ) -> dict:
        """Scroll the wheel. Positive dy scrolls up, negative scrolls down."""
        try:
            return {"ok": True, **ops.mouse_scroll(ctx, dx=dx, dy=dy, x=x, y=y)}
        except Exception as exc:
            return _fail(exc)

    # --------------------------------------------------------------- keyboard
    @mcp.tool()
    def type_text(text: str, method: str = "auto", interval_ms: int = 0) -> dict:
        """Type text into the focused window.

        method: "auto" (types ASCII, pastes non-ASCII like Turkish/emoji),
        "type" or "paste".
        """
        try:
            return {
                "ok": True,
                **ops.type_text(ctx, text, method=method, interval_ms=interval_ms),
            }
        except Exception as exc:
            return _fail(exc)

    @mcp.tool()
    def key_press(combo: str) -> dict:
        """Press a key or combo, e.g. "enter", "ctrl+s", "alt+tab", "ctrl+shift+t"."""
        try:
            return {"ok": True, **ops.key_press(ctx, combo)}
        except Exception as exc:
            return _fail(exc)

    # ---------------------------------------------------------------- windows
    @mcp.tool()
    def window_focus(query: str) -> dict:
        """Bring a window to the foreground by a case-insensitive title or process match."""
        try:
            return {"ok": True, **ops.window_focus(ctx, query)}
        except Exception as exc:
            return _fail(exc)

    # -------------------------------------------------------------- clipboard
    @mcp.tool()
    def clipboard_write(text: str) -> dict:
        """Replace the clipboard contents with text."""
        try:
            return {"ok": True, **ops.clipboard_write(ctx, text)}
        except Exception as exc:
            return _fail(exc)

    # ------------------------------------------------------------------ misc
    @mcp.tool()
    def wait(seconds: float = 1.0) -> dict:
        """Sleep for a fixed number of seconds (0..300).

        Prefer `wait_for_text`, `wait_for_change`, `wait_for_window` or
        `wait_for_image`: they return as soon as the app reacts.
        """
        try:
            return {"ok": True, **ops.wait(ctx, seconds=seconds)}
        except Exception as exc:
            return _fail(exc)

    @mcp.tool()
    def wait_for_text(
        text: str,
        timeout_s: float = 15.0,
        region: str | None = None,
        monitor: int = 0,
        min_score: float = 0.5,
        scale: float = 1.0,
        until: str = "appear",
        engine: str | None = None,
        context: str | None = None,
        context_score: float = 0.75,
    ) -> dict:
        """Block until text appears (or disappears) on screen.

        Returns immediately on success; on timeout returns ok=false with
        kind="timeout". Use this instead of `wait(seconds)` after clicking or
        sending a command. `until="disappear"` waits for a spinner to go away.
        `context` requires the same visual row to contain that word, so
        `text="Export", context="PDF"` waits for the PDF menu entry
        specifically.
        """
        try:
            result = ops_wait.wait_for_text(
                ctx,
                text,
                timeout_s=timeout_s,
                monitor=monitor,
                region=region,
                min_score=min_score,
                scale=scale,
                engine=engine,
                until=until,
                context=context,
                context_score=context_score,
            )
        except Exception as exc:
            return _fail(exc)
        return _wait_reply(result, "Text did not reach the requested state in time.")

    @mcp.tool()
    def wait_for_change(
        monitor: int = 0,
        region: str | None = None,
        timeout_s: float = 15.0,
        interval_s: float = 0.3,
        threshold: float = 0.01,
    ) -> dict:
        """Block until the screen (or a region) stops looking the same.

        threshold is the fraction of changed pixels that counts as a change
        (0.01 = 1%). Good for "the app drew something new".
        """
        try:
            result = ops_wait.wait_for_change(
                ctx,
                monitor=monitor,
                region=region,
                timeout_s=timeout_s,
                interval_s=interval_s,
                threshold=threshold,
            )
        except Exception as exc:
            return _fail(exc)
        return _wait_reply(result, "Nothing changed on screen within the timeout.")

    @mcp.tool()
    def wait_until_stable(
        monitor: int = 0,
        region: str | None = None,
        timeout_s: float = 15.0,
        quiet_s: float = 0.8,
        threshold: float = 0.002,
    ) -> dict:
        """Block until the screen (or a region) stops changing for quiet_s.

        Use this before OCR/clicking a menu or panel that animates in. A list
        that is still drawing is the usual cause of a wrong or partial read.
        """
        try:
            result = ops_wait.wait_until_stable(
                ctx,
                monitor=monitor,
                region=region,
                timeout_s=timeout_s,
                quiet_s=quiet_s,
                threshold=threshold,
            )
        except Exception as exc:
            return _fail(exc)
        return _wait_reply(result, "The screen never settled within the timeout.")

    @mcp.tool()
    def wait_for_window(
        query: str,
        timeout_s: float = 15.0,
        state: str = "focused",
    ) -> dict:
        """Block until a window exists, is visible, or is focused.

        query: case-insensitive title or process match.
        state: "exists", "visible" or "focused".
        """
        try:
            result = ops_wait.wait_for_window(
                ctx, query, timeout_s=timeout_s, state=state
            )
        except Exception as exc:
            return _fail(exc)
        return _wait_reply(result, "The window did not reach the requested state.")

    @mcp.tool()
    def wait_for_image(
        template_path: str,
        timeout_s: float = 15.0,
        region: str | None = None,
        monitor: int = 0,
        threshold: float = 0.8,
    ) -> dict:
        """Block until a template image (icon, button) appears on screen."""
        try:
            result = ops_wait.wait_for_image(
                ctx,
                template_path,
                timeout_s=timeout_s,
                monitor=monitor,
                region=region,
                threshold=threshold,
            )
        except Exception as exc:
            return _fail(exc)
        return _wait_reply(result, "The template image did not appear in time.")

    @mcp.tool()
    def shell_exec(command: str, timeout_s: float = 30.0, cwd: str | None = None) -> dict:
        """Run a shell command and return exit code, stdout and stderr.

        Requires the "system" scope and explicit user approval (unless the
        instance was started with GAZEGRIP_APPROVAL=auto).
        """
        try:
            return {"ok": True, **ops.shell_exec(ctx, command, timeout_s=timeout_s, cwd=cwd)}
        except Exception as exc:
            return _fail(exc)

    # --------------------------------------------------- accessibility tree
    @mcp.tool()
    def ui_tree(
        window: str | None = None,
        depth: int = 4,
        max_nodes: int = 150,
        include_text: bool = False,
    ) -> dict:
        """List interactive UI elements of a window via the OS accessibility tree.

        Each element carries an absolute `center` you can pass straight to
        `mouse_click`, plus `role`, `name`, `enabled` and (for inputs) `value`.
        window: case-insensitive title/process match; omit for the focused window.
        Start with depth 4 / max_nodes 150; raise them only if something is missing.
        """
        try:
            return {
                "ok": True,
                **ops_ui.ui_tree(
                    ctx,
                    window=window,
                    depth=depth,
                    max_nodes=max_nodes,
                    include_text=include_text,
                ),
            }
        except Exception as exc:
            return _fail(exc)

    @mcp.tool()
    def ui_find(
        query: str,
        role: str | None = None,
        window: str | None = None,
        min_score: float = 0.6,
        max_results: int = 5,
    ) -> dict:
        """Find UI elements by name (fuzzy) and optional role, e.g. role="Button".

        Returns every candidate plus `ambiguous`. If two distinct controls match,
        narrow with `window`/`role` or pick one with `ui_click(index=N)`.
        """
        try:
            return {
                "ok": True,
                **ops_ui.ui_find(
                    ctx,
                    query,
                    role=role,
                    window=window,
                    min_score=min_score,
                    max_results=max_results,
                ),
            }
        except Exception as exc:
            return _fail(exc)

    @mcp.tool()
    async def ui_click(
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
        mcp_ctx: Context | None = None,
    ) -> dict:
        """Click a UI element by name (preferred) or at raw coordinates.

        Uses the accessibility invoke pattern when possible, so it works even if
        the window is partially covered. `require_unique` (default on) refuses
        to click when several controls share the name and returns the
        candidates; pass `index=N` to choose one deliberately.
        `on_ambiguous="ask"` asks the human which one; `expect_text` verifies.
        """
        def run(chosen: int | None = None, ask: str = "refuse") -> dict:
            return ops_ui.ui_click(
                ctx,
                query=query,
                role=role,
                window=window,
                x=x,
                y=y,
                button=button,
                clicks=clicks,
                min_score=min_score,
                index=chosen,
                require_unique=require_unique,
                on_ambiguous=ask,
                expect_text=expect_text,
                timeout_s=timeout_s,
            )

        try:
            result = run(chosen=index, ask=on_ambiguous)
            result = await _ask_and_retry(
                mcp_ctx, result, on_ambiguous, lambda chosen: run(chosen=chosen)
            )
            return {"ok": True, **result}
        except Exception as exc:
            return _fail(exc)

    @mcp.tool()
    async def ui_set_value(
        query: str,
        text: str,
        role: str | None = None,
        window: str | None = None,
        min_score: float = 0.6,
        index: int | None = None,
        require_unique: bool = True,
        on_ambiguous: str = "refuse",
        mcp_ctx: Context | None = None,
    ) -> dict:
        """Type into a text field found by its accessibility name or label.

        Refuses when several fields match, rather than filling the wrong one.
        `on_ambiguous="ask"` asks the human which field to fill.
        """
        def run(chosen: int | None = None, ask: str = "refuse") -> dict:
            return ops_ui.ui_set_value(
                ctx,
                query,
                text,
                role=role,
                window=window,
                min_score=min_score,
                index=chosen,
                require_unique=require_unique,
                on_ambiguous=ask,
            )

        try:
            result = run(chosen=index, ask=on_ambiguous)
            result = await _ask_and_retry(
                mcp_ctx, result, on_ambiguous, lambda chosen: run(chosen=chosen)
            )
            return {"ok": True, **result}
        except Exception as exc:
            return _fail(exc)

    # ---------------------------------------------------------------- vision
    @mcp.tool()
    def ocr(
        monitor: int = 0,
        region: str | None = None,
        min_score: float = 0.0,
        scale: float = 1.0,
        enhance: bool = False,
        engine: str | None = None,
        compact: bool = False,
        max_blocks: int = 0,
    ) -> dict:
        """Read all text on screen (or a region) with OCR.

        Returns blocks with text, score and absolute `center` coordinates, plus
        the engine that was used. Works in any installed language: Windows OCR
        is preferred, RapidOCR is the fallback.
        `scale=2` helps with small text; `enhance=true` boosts contrast.
        `compact=true` returns `lines` as "text@x,y" instead of full blocks
        (2-4x fewer tokens); `max_blocks` caps how many are returned.
        """
        try:
            result = ops_vision.ocr(
                ctx,
                monitor=monitor,
                region=region,
                min_score=min_score,
                scale=scale,
                enhance=enhance,
                engine=engine,
            )
            if not compact:
                return {"ok": True, **result}
            blocks = result.get("blocks") or []
            if max_blocks and max_blocks > 0:
                blocks = blocks[:max_blocks]
            lines = [
                f'{block["text"]}@{block["center"][0]},{block["center"][1]}'
                for block in blocks
            ]
            return {
                "ok": True,
                "count": result.get("count"),
                "returned": len(lines),
                "engine": result.get("engine"),
                "cached": result.get("cached"),
                "lines": lines,
            }
        except Exception as exc:
            return _fail(exc)

    @mcp.tool()
    def find_text(
        text: str,
        monitor: int = 0,
        region: str | None = None,
        min_score: float = 0.5,
        max_results: int = 5,
        scale: float = 1.0,
        enhance: bool = False,
        engine: str | None = None,
        context: str | None = None,
        context_score: float = 0.75,
    ) -> dict:
        """Locate on-screen text and return matches with absolute `center` points.

        `min_score` is 0..1; exact/substring matches score highest. Use this when
        a control has no accessibility name. Try `scale=2` for small labels.
        The reply includes `rows` (visual lines) and `ambiguous`; when two lines
        match, pass `context` with a word that only appears on the intended row
        (e.g. `context="PDF"` for the "Export as PDF" entry).
        """
        try:
            return {
                "ok": True,
                **ops_vision.find_text(
                    ctx,
                    text,
                    monitor=monitor,
                    region=region,
                    min_score=min_score,
                    max_results=max_results,
                    scale=scale,
                    enhance=enhance,
                    engine=engine,
                    context=context,
                    context_score=context_score,
                ),
            }
        except Exception as exc:
            return _fail(exc)

    @mcp.tool()
    def pick_text(
        text: str,
        monitor: int = 0,
        region: str | None = None,
        min_score: float = 0.5,
        max_results: int = 5,
        scale: float = 1.0,
        enhance: bool = False,
        engine: str | None = None,
        context: str | None = None,
        context_score: float = 0.75,
    ) -> dict:
        """List candidate rows for a label and say whether it is ambiguous.

        Use this before clicking a menu entry. If two entries share a label
        (two "Export" commands, one for PDF and one for an image), pass
        `context` with a word shown on the same row. Each row carries `text`,
        `center` and `bounds`, so the caller can choose deliberately.
        """
        try:
            return {"ok": True, **ops_vision.pick_text(
                ctx,
                text,
                monitor=monitor,
                region=region,
                min_score=min_score,
                max_results=max_results,
                scale=scale,
                enhance=enhance,
                engine=engine,
                context=context,
                context_score=context_score,
            )}
        except Exception as exc:
            return _fail(exc)

    @mcp.tool()
    def find_image(
        template_path: str,
        monitor: int = 0,
        region: str | None = None,
        threshold: float = 0.8,
        max_results: int = 5,
    ) -> dict:
        """Find a template image (icon, button picture) on screen.

        template_path: path to a PNG/JPEG crop on this machine.
        threshold: 0..1 correlation cutoff; 0.8 is a good default.
        """
        try:
            return {
                "ok": True,
                **ops_vision.find_image(
                    ctx,
                    template_path,
                    monitor=monitor,
                    region=region,
                    threshold=threshold,
                    max_results=max_results,
                ),
            }
        except Exception as exc:
            return _fail(exc)

    @mcp.tool()
    async def click_text(
        text: str,
        monitor: int = 0,
        region: str | None = None,
        min_score: float = 0.6,
        button: str = "left",
        clicks: int = 1,
        scale: float = 1.0,
        engine: str | None = None,
        context: str | None = None,
        context_score: float = 0.75,
        index: int | None = None,
        require_unique: bool = True,
        on_ambiguous: str = "refuse",
        expect_text: str | None = None,
        timeout_s: float = 10.0,
        mcp_ctx: Context | None = None,
    ) -> dict:
        """Find text with OCR and click its center in one step.

        For duplicate labels, pass `context` (a word on the same visual row,
        e.g. the bot or app name). `require_unique` (default on) refuses to
        click when several rows match and returns the candidates instead;
        `index` picks a specific candidate from `pick_text`.
        `on_ambiguous="ask"` asks the human which row to use and clicks the
        answer (falls back to returning the options if the client cannot ask).
        `expect_text` waits for that text after the click and sets `verified`.
        """
        def run(chosen: int | None = None, ask: str = "refuse") -> dict:
            return ops_vision.click_text(
                ctx,
                text,
                monitor=monitor,
                region=region,
                min_score=min_score,
                button=button,
                clicks=clicks,
                scale=scale,
                engine=engine,
                context=context,
                context_score=context_score,
                index=chosen,
                require_unique=require_unique,
                on_ambiguous=ask,
                expect_text=expect_text,
                timeout_s=timeout_s,
            )

        try:
            result = run(chosen=index, ask=on_ambiguous)
            result = await _ask_and_retry(
                mcp_ctx, result, on_ambiguous, lambda chosen: run(chosen=chosen)
            )
            return {"ok": True, **result}
        except Exception as exc:
            return _fail(exc)

    @mcp.tool()
    async def click_image(
        template_path: str,
        monitor: int = 0,
        region: str | None = None,
        threshold: float = 0.8,
        button: str = "left",
        max_results: int = 5,
        index: int | None = None,
        require_unique: bool = True,
        on_ambiguous: str = "refuse",
        expect_text: str | None = None,
        timeout_s: float = 10.0,
        mcp_ctx: Context | None = None,
    ) -> dict:
        """Find a template image and click its center in one step.

        A repeated icon is not a reason to pick one at random: with
        `require_unique` (default on) the call returns every match instead of
        clicking. Narrow `region`, pass `index`, or set it to false if any
        match is acceptable. `on_ambiguous="ask"` asks the human which match to
        use; `expect_text` verifies the click.
        """
        def run(chosen: int | None = None, ask: str = "refuse") -> dict:
            return ops_vision.click_image(
                ctx,
                template_path,
                monitor=monitor,
                region=region,
                threshold=threshold,
                button=button,
                max_results=max_results,
                index=chosen,
                require_unique=require_unique,
                on_ambiguous=ask,
                expect_text=expect_text,
                timeout_s=timeout_s,
            )

        try:
            result = run(chosen=index, ask=on_ambiguous)
            result = await _ask_and_retry(
                mcp_ctx, result, on_ambiguous, lambda chosen: run(chosen=chosen)
            )
            return {"ok": True, **result}
        except Exception as exc:
            return _fail(exc)

    return mcp
