"""Vision operations: OCR, text search, template matching.

Public functions gate themselves through ``ctx.security`` exactly once. The
``*_raw`` helpers skip that gate so polling loops (``wait_for_text`` and
friends) can call them hundreds of times without flooding the audit log.
"""

from __future__ import annotations

import difflib
import re
from pathlib import Path

from ..platforms.base import Capture
from ..security import Risk
from ..vision import decode_image, match_template, recognize
from . import ops
from .context import Context

_TR_MAP = str.maketrans(
    {
        "ı": "i",
        "İ": "i",
        "ş": "s",
        "Ş": "s",
        "ğ": "g",
        "Ğ": "g",
        "ç": "c",
        "Ç": "c",
        "ö": "o",
        "Ö": "o",
        "ü": "u",
        "Ü": "u",
    }
)


def normalize(text: str) -> str:
    """Case- and accent-insensitive comparison key (Turkish aware)."""
    return re.sub(r"\s+", " ", text.translate(_TR_MAP).casefold()).strip()


def match_score(needle: str, haystack: str, ocr_score: float = 1.0) -> float:
    """Score a normalized needle against a normalized OCR block (0..1)."""
    if not haystack:
        return 0.0
    if haystack == needle:
        return 1.0
    if needle in haystack:
        return 0.9
    if len(haystack) >= 3 and haystack in needle:
        return 0.8
    return difflib.SequenceMatcher(None, needle, haystack).ratio() * ocr_score


def native_capture(ctx: Context, monitor: int, region: str | None) -> Capture:
    # max_width=0 disables downscaling: OCR needs the native pixels.
    return ctx.screen.capture(
        monitor=monitor, region=ops.parse_region(region), max_width=0
    )


def _read(
    ctx: Context,
    monitor: int,
    region: str | None,
    *,
    scale: float,
    grayscale: bool,
    enhance: bool,
    engine: str | None,
):
    capture = native_capture(ctx, monitor, region)
    image = decode_image(capture.data)
    blocks, used = recognize(
        image,
        origin=(capture.left, capture.top),
        scale=scale,
        grayscale=grayscale,
        enhance=enhance,
        engine=engine,
    )
    return blocks, used


# --------------------------------------------------------------------------
# OCR
# --------------------------------------------------------------------------
def ocr(
    ctx: Context,
    monitor: int = 0,
    region: str | None = None,
    min_score: float = 0.0,
    scale: float = 1.0,
    grayscale: bool = False,
    enhance: bool = False,
    engine: str | None = None,
) -> dict:
    ctx.security.require(
        tool="ocr",
        scope="read",
        risk=Risk.SAFE,
        summary=f"run OCR on monitor={monitor} region={region} scale={scale}",
    )
    blocks, used = _read(
        ctx,
        monitor,
        region,
        scale=scale,
        grayscale=grayscale,
        enhance=enhance,
        engine=engine,
    )
    items = [block.as_dict() for block in blocks if block.score >= min_score]
    return {"count": len(items), "engine": used, "blocks": items}


def find_text_raw(
    ctx: Context,
    text: str,
    monitor: int = 0,
    region: str | None = None,
    min_score: float = 0.5,
    max_results: int = 5,
    scale: float = 1.0,
    enhance: bool = False,
    engine: str | None = None,
) -> dict:
    """Ungated text search, for polling loops. Never writes an audit entry."""
    blocks, used = _read(
        ctx,
        monitor,
        region,
        scale=scale,
        grayscale=False,
        enhance=enhance,
        engine=engine,
    )

    needle = normalize(text)
    scored: list[tuple[float, object]] = []
    for block in blocks:
        score = match_score(needle, normalize(block.text), block.score)
        if score >= min_score:
            scored.append((score, block))

    scored.sort(key=lambda item: item[0], reverse=True)
    matches = []
    for score, block in scored[: max(1, max_results)]:
        entry = block.as_dict()
        entry["match_score"] = round(score, 3)
        matches.append(entry)

    return {
        "found": bool(matches),
        "count": len(matches),
        "engine": used,
        "matches": matches,
    }


def find_text(
    ctx: Context,
    text: str,
    monitor: int = 0,
    region: str | None = None,
    min_score: float = 0.5,
    max_results: int = 5,
    scale: float = 1.0,
    enhance: bool = False,
    engine: str | None = None,
) -> dict:
    ctx.security.require(
        tool="find_text",
        scope="read",
        risk=Risk.SAFE,
        summary=f"find text '{text}'",
        args={"text": text},
    )
    return find_text_raw(
        ctx,
        text,
        monitor=monitor,
        region=region,
        min_score=min_score,
        max_results=max_results,
        scale=scale,
        enhance=enhance,
        engine=engine,
    )


# --------------------------------------------------------------------------
# template matching
# --------------------------------------------------------------------------
def _template(template_path: str):
    path = Path(template_path).expanduser()
    if not path.is_file():
        raise FileNotFoundError(f"template not found: {path}")
    return decode_image(path.read_bytes())


def find_image_raw(
    ctx: Context,
    template_path: str,
    monitor: int = 0,
    region: str | None = None,
    threshold: float = 0.8,
    max_results: int = 5,
) -> dict:
    """Ungated template match, for polling loops."""
    template = _template(template_path)
    capture = native_capture(ctx, monitor, region)
    screen = decode_image(capture.data)
    matches = match_template(
        screen,
        template,
        threshold=threshold,
        max_results=max_results,
        origin=(capture.left, capture.top),
    )
    return {
        "found": bool(matches),
        "count": len(matches),
        "matches": [match.as_dict() for match in matches],
    }


def find_image(
    ctx: Context,
    template_path: str,
    monitor: int = 0,
    region: str | None = None,
    threshold: float = 0.8,
    max_results: int = 5,
) -> dict:
    ctx.security.require(
        tool="find_image",
        scope="read",
        risk=Risk.SAFE,
        summary=f"find image '{template_path}' threshold={threshold}",
        args={"template_path": template_path},
    )
    return find_image_raw(
        ctx,
        template_path,
        monitor=monitor,
        region=region,
        threshold=threshold,
        max_results=max_results,
    )


# --------------------------------------------------------------------------
# combined actions
# --------------------------------------------------------------------------
def click_text(
    ctx: Context,
    text: str,
    monitor: int = 0,
    region: str | None = None,
    min_score: float = 0.6,
    button: str = "left",
    clicks: int = 1,
    scale: float = 1.0,
    engine: str | None = None,
) -> dict:
    result = find_text(
        ctx,
        text,
        monitor=monitor,
        region=region,
        min_score=min_score,
        max_results=1,
        scale=scale,
        engine=engine,
    )
    if not result["found"]:
        return {"clicked": False, "reason": f"text '{text}' not found on screen"}
    match = result["matches"][0]
    x, y = match["center"]
    ops.mouse_click(ctx, x, y, button=button, clicks=clicks)
    return {"clicked": True, "at": [x, y], **match}


def click_image(
    ctx: Context,
    template_path: str,
    monitor: int = 0,
    region: str | None = None,
    threshold: float = 0.8,
    button: str = "left",
) -> dict:
    result = find_image(
        ctx,
        template_path,
        monitor=monitor,
        region=region,
        threshold=threshold,
        max_results=1,
    )
    if not result["found"]:
        return {"clicked": False, "reason": f"template '{template_path}' not found"}
    match = result["matches"][0]
    x, y = match["center"]
    ops.mouse_click(ctx, x, y, button=button)
    return {"clicked": True, "at": [x, y], **match}
