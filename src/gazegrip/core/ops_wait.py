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
from ..vision import decode_image, recognize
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
    interval_s: float = 0.2,
    monitor: int = 0,
    region: str | None = None,
    min_score: float = 0.5,
    scale: float = 1.0,
    enhance: bool = False,
    engine: str | None = None,
    until: str = "appear",
    context: str | None = None,
    context_score: float = 0.75,
    change_threshold: float = 0.0002,
) -> dict:
    """Wait until text appears (``until="appear"``) or disappears.

    ``context`` requires the same visual row to contain that word too, which
    makes menu waits specific (``text="/rank", context="Tatsu"``).

    OCR runs only when the pixels actually changed (``change_threshold`` is the
    fraction of changed pixels that counts as a change). Polling an unchanged
    screen therefore costs one cheap capture per attempt instead of a full OCR
    pass, which is what makes short intervals affordable.
    """
    until = until.strip().lower()
    if until not in {"appear", "disappear"}:
        raise ValueError("until must be 'appear' or 'disappear'")
    if not 0 <= change_threshold <= 1:
        raise ValueError("change_threshold must be between 0 and 1")
    _validate(timeout_s, interval_s)

    ctx.security.require(
        tool="wait_for_text",
        scope="read",
        risk=Risk.SAFE,
        summary=f"wait for text '{text}' to {until} (timeout {timeout_s:g}s)",
        args={"text": text, "until": until, "context": context},
    )

    start = time.monotonic()
    attempts = 0
    ocr_runs = 0
    baseline = None
    last: dict = {
        "found": False,
        "matches": [],
        "rows": [],
        "ambiguous": False,
        "engine": None,
    }
    while True:
        attempts += 1
        capture, _cached = ops_vision.capture_frame(
            ctx, monitor, region, fresh=True
        )
        image = decode_image(capture.data)
        if baseline is None or _diff(baseline, image)[0] >= change_threshold:
            blocks, used = recognize(
                image,
                origin=(capture.left, capture.top),
                scale=scale,
                grayscale=False,
                enhance=enhance,
                engine=engine,
            )
            last = ops_vision.text_result(
                blocks,
                used,
                text,
                min_score=min_score,
                max_results=3,
                context=context,
                context_score=context_score,
            )
            baseline = image
            ocr_runs += 1

        satisfied = last["found"] if until == "appear" else not last["found"]
        if satisfied or time.monotonic() - start >= timeout_s:
            return {
                "satisfied": satisfied,
                "timed_out": not satisfied,
                "found": last["found"],
                "until": until,
                "elapsed_s": _elapsed(start),
                "attempts": attempts,
                "ocr_runs": ocr_runs,
                "engine": last.get("engine"),
                "ambiguous": last.get("ambiguous", False),
                "matches": last["matches"],
                "rows": last.get("rows", []),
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


def wait_until_stable(
    ctx: Context,
    monitor: int = 0,
    region: str | None = None,
    timeout_s: float = 15.0,
    interval_s: float = 0.25,
    quiet_s: float = 0.8,
    threshold: float = 0.002,
) -> dict:
    """Wait until the picture stops changing for ``quiet_s`` seconds.

    Menus and animated panels are the usual reason an OCR read lands on a
    half-drawn list. Settle first, then read or click.
    """
    _validate(timeout_s, interval_s)
    if quiet_s < 0:
        raise ValueError("quiet_s must be >= 0")
    if not 0 < threshold <= 1:
        raise ValueError("threshold must be between 0 and 1 (fraction of pixels)")

    ctx.security.require(
        tool="wait_until_stable",
        scope="read",
        risk=Risk.SAFE,
        summary=f"wait for screen to settle monitor={monitor} region={region}",
    )

    baseline, _capture = _frame(ctx, monitor, region)
    start = time.monotonic()
    last_change = start
    attempts = 0
    last_ratio = 0.0
    while True:
        attempts += 1
        current, _current_capture = _frame(ctx, monitor, region)
        ratio, _bbox = _diff(baseline, current)
        last_ratio = ratio
        now = time.monotonic()
        if ratio >= threshold:
            baseline = current
            last_change = now
        if now - last_change >= quiet_s:
            return {
                "satisfied": True,
                "timed_out": False,
                "stable": True,
                "quiet_s": quiet_s,
                "diff": round(last_ratio, 4),
                "elapsed_s": _elapsed(start),
                "attempts": attempts,
            }
        if now - start >= timeout_s:
            return {
                "satisfied": False,
                "timed_out": True,
                "stable": False,
                "quiet_s": quiet_s,
                "diff": round(last_ratio, 4),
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
    interval_s: float = 0.2,
    monitor: int = 0,
    region: str | None = None,
    threshold: float = 0.8,
    change_threshold: float = 0.0002,
) -> dict:
    """Wait until a template image shows up on screen.

    Like ``wait_for_text``, the template is matched only when the frame has
    changed, so a short interval does not spend the whole wait on template
    matching.
    """
    _validate(timeout_s, interval_s)
    if not 0 <= change_threshold <= 1:
        raise ValueError("change_threshold must be between 0 and 1")

    ctx.security.require(
        tool="wait_for_image",
        scope="read",
        risk=Risk.SAFE,
        summary=f"wait for image '{template_path}' threshold={threshold}",
        args={"template_path": template_path},
    )

    start = time.monotonic()
    attempts = 0
    match_runs = 0
    baseline = None
    last: dict = {"found": False, "matches": []}
    while True:
        attempts += 1
        capture, _cached = ops_vision.capture_frame(
            ctx, monitor, region, fresh=True
        )
        image = decode_image(capture.data)
        if baseline is None or _diff(baseline, image)[0] >= change_threshold:
            last = ops_vision.image_result(
                image,
                template_path,
                threshold=threshold,
                max_results=3,
                origin=(capture.left, capture.top),
            )
            baseline = image
            match_runs += 1

        if last["found"] or time.monotonic() - start >= timeout_s:
            satisfied = last["found"]
            return {
                "satisfied": satisfied,
                "timed_out": not satisfied,
                "found": satisfied,
                "elapsed_s": _elapsed(start),
                "attempts": attempts,
                "match_runs": match_runs,
                "matches": last["matches"],
            }
        _pause(interval_s, start, timeout_s)
