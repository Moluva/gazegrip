"""Wait for a condition instead of sleeping a fixed number of seconds.

Fixed sleeps are the main source of flaky UI automation: too short and the
action misses, too long and every step crawls. These helpers poll the real
state and return as soon as it changes.

Each helper asks for the ``read`` scope once, then polls cheap internal
functions, so the audit log gets one entry per wait rather than one per poll.
"""

from __future__ import annotations

import time

from ..security import Risk
from ..vision import decode_image
from . import ops_vision
from .context import Context

MAX_TIMEOUT_S = 300.0
MIN_INTERVAL_S = 0.05
MAX_INTERVAL_S = 5.0


def _validate(timeout_s: float, interval_s: float) -> None:
    if not 0 <= timeout_s <= MAX_TIMEOUT_S:
        raise ValueError(f"timeout_s must be between 0 and {MAX_TIMEOUT_S:g}")
    if not MIN_INTERVAL_S <= interval_s <= MAX_INTERVAL_S:
        raise ValueError(
            f"interval_s must be between {MIN_INTERVAL_S:g} and {MAX_INTERVAL_S:g}"
        )


def _elapsed(start: float) -> float:
    return round(time.monotonic() - start, 3)


def _pause(interval_s: float, start: float, timeout_s: float) -> None:
    remaining = timeout_s - (time.monotonic() - start)
    time.sleep(max(0.0, min(interval_s, remaining)))


def wait_for_text(
    ctx: Context,
    text: str,
    timeout_s: float = 15.0,
    interval_s: float = 0.4,
    monitor: int = 0,
    region: str | None = None,
    min_score: float = 0.5,
    scale: float = 1.0,
    enhance: bool = False,
    engine: str | None = None,
    until: str = "appear",
) -> dict:
    """Wait until text appears (``until="appear"``) or disappears."""
    until = until.strip().lower()
    if until not in {"appear", "disappear"}:
        raise ValueError("until must be 'appear' or 'disappear'")
    _validate(timeout_s, interval_s)

    ctx.security.require(
        tool="wait_for_text",
        scope="read",
        risk=Risk.SAFE,
        summary=f"wait for text '{text}' to {until} (timeout {timeout_s:g}s)",
        args={"text": text, "until": until},
    )

    start = time.monotonic()
    attempts = 0
    last: dict = {"found": False, "matches": [], "engine": None}
    while True:
        attempts += 1
        last = ops_vision.find_text_raw(
            ctx,
            text,
            monitor=monitor,
            region=region,
            min_score=min_score,
            max_results=3,
            scale=scale,
            enhance=enhance,
            engine=engine,
        )
        satisfied = last["found"] if until == "appear" else not last["found"]
        if satisfied:
            return {
                "satisfied": True,
                "timed_out": False,
                "found": last["found"],
                "until": until,
                "elapsed_s": _elapsed(start),
                "attempts": attempts,
                "engine": last.get("engine"),
                "matches": last["matches"],
            }
        if time.monotonic() - start >= timeout_s:
            return {
                "satisfied": False,
                "timed_out": True,
                "found": last["found"],
                "until": until,
                "elapsed_s": _elapsed(start),
                "attempts": attempts,
                "engine": last.get("engine"),
                "matches": last["matches"],
            }
        _pause(interval_s, start, timeout_s)


def _diff(a, b) -> tuple[float, list[int] | None]:
    """Fraction of changed pixels plus a bounding box, relative to the capture."""
    import cv2
    import numpy as np

    if a.shape != b.shape:
        return 1.0, None
    gray_a = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY)
    gray_b = cv2.cvtColor(b, cv2.COLOR_BGR2GRAY)
    delta = cv2.absdiff(gray_a, gray_b)
    mask = delta > 16
    ratio = float(mask.mean())
    if not mask.any():
        return ratio, None
    ys, xs = np.nonzero(mask)
    bbox = [
        int(xs.min()),
        int(ys.min()),
        int(xs.max() - xs.min() + 1),
        int(ys.max() - ys.min() + 1),
    ]
    return ratio, bbox


def _frame(ctx: Context, monitor: int, region: str | None):
    capture = ops_vision.native_capture(ctx, monitor, region)
    return decode_image(capture.data), capture


def wait_for_change(
    ctx: Context,
    monitor: int = 0,
    region: str | None = None,
    timeout_s: float = 15.0,
    interval_s: float = 0.3,
    threshold: float = 0.01,
) -> dict:
    """Wait until a region stops looking the same (spinner -> result)."""
    _validate(timeout_s, interval_s)
    if not 0 < threshold <= 1:
        raise ValueError("threshold must be between 0 and 1 (fraction of pixels)")

    ctx.security.require(
        tool="wait_for_change",
        scope="read",
        risk=Risk.SAFE,
        summary=f"wait for pixels to change monitor={monitor} region={region}",
    )

    baseline, capture = _frame(ctx, monitor, region)
    start = time.monotonic()
    attempts = 0
    last_ratio = 0.0
    while True:
        attempts += 1
        current, current_capture = _frame(ctx, monitor, region)
        ratio, bbox = _diff(baseline, current)
        last_ratio = ratio
        if ratio >= threshold:
            absolute = None
            if bbox is not None:
                absolute = [
                    current_capture.left + bbox[0],
                    current_capture.top + bbox[1],
                    bbox[2],
                    bbox[3],
                ]
            return {
                "satisfied": True,
                "timed_out": False,
                "changed": True,
                "diff": round(ratio, 4),
                "threshold": threshold,
                "bbox": absolute,
                "elapsed_s": _elapsed(start),
                "attempts": attempts,
            }
        if time.monotonic() - start >= timeout_s:
            return {
                "satisfied": False,
                "timed_out": True,
                "changed": False,
                "diff": round(last_ratio, 4),
                "threshold": threshold,
                "bbox": None,
                "elapsed_s": _elapsed(start),
                "attempts": attempts,
            }
        _pause(interval_s, start, timeout_s)


def wait_for_window(
    ctx: Context,
    query: str,
    timeout_s: float = 15.0,
    interval_s: float = 0.4,
    state: str = "focused",
) -> dict:
    """Wait until a window exists, is visible, or is focused.

    ``state``: ``"exists"`` (listed at all), ``"visible"`` (not minimized) or
    ``"focused"`` (has keyboard focus). Matching is a case-insensitive
    substring of the title or process name.
    """
    state = state.strip().lower()
    if state not in {"exists", "visible", "focused"}:
        raise ValueError("state must be 'exists', 'visible' or 'focused'")
    _validate(timeout_s, interval_s)

    ctx.security.require(
        tool="wait_for_window",
        scope="read",
        risk=Risk.SAFE,
        summary=f"wait for window '{query}' state={state}",
        args={"query": query, "state": state},
    )

    needle = query.casefold()
    start = time.monotonic()
    attempts = 0
    last: dict | None = None
    while True:
        attempts += 1
        matches = [
            window
            for window in ctx.windows.list()
            if needle in window.title.casefold() or needle in window.process.casefold()
        ]
        chosen = next((w for w in matches if w.focused), matches[0] if matches else None)
        last = chosen.as_dict() if chosen else None

        if state == "exists":
            satisfied = bool(matches)
        elif state == "visible":
            satisfied = any(not w.minimized for w in matches)
        else:
            satisfied = any(w.focused for w in matches)

        if satisfied:
            return {
                "satisfied": True,
                "timed_out": False,
                "state": state,
                "window": last,
                "elapsed_s": _elapsed(start),
                "attempts": attempts,
            }
        if time.monotonic() - start >= timeout_s:
            return {
                "satisfied": False,
                "timed_out": True,
                "state": state,
                "window": last,
                "elapsed_s": _elapsed(start),
                "attempts": attempts,
            }
        _pause(interval_s, start, timeout_s)


def wait_for_image(
    ctx: Context,
    template_path: str,
    timeout_s: float = 15.0,
    interval_s: float = 0.4,
    monitor: int = 0,
    region: str | None = None,
    threshold: float = 0.8,
) -> dict:
    """Wait until a template image shows up on screen."""
    _validate(timeout_s, interval_s)

    ctx.security.require(
        tool="wait_for_image",
        scope="read",
        risk=Risk.SAFE,
        summary=f"wait for image '{template_path}' threshold={threshold}",
        args={"template_path": template_path},
    )

    start = time.monotonic()
    attempts = 0
    last: dict = {"found": False, "matches": []}
    while True:
        attempts += 1
        last = ops_vision.find_image_raw(
            ctx,
            template_path,
            monitor=monitor,
            region=region,
            threshold=threshold,
            max_results=3,
        )
        if last["found"]:
            return {
                "satisfied": True,
                "timed_out": False,
                "found": True,
                "elapsed_s": _elapsed(start),
                "attempts": attempts,
                "matches": last["matches"],
            }
        if time.monotonic() - start >= timeout_s:
            return {
                "satisfied": False,
                "timed_out": True,
                "found": False,
                "elapsed_s": _elapsed(start),
                "attempts": attempts,
                "matches": [],
            }
        _pause(interval_s, start, timeout_s)
