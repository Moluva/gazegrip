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
from . import ops, vision_cache
from .choices import needs_choice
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


def group_rows(blocks, *, tolerance: float = 0.6) -> list[dict]:
    """Group OCR blocks into visual rows (one line of a list, menu or table)."""
    rows: list[dict] = []
    for block in sorted(blocks, key=lambda b: (b.top + b.height / 2, b.left)):
        cy = block.top + block.height / 2
        target = None
        for row in rows:
            row_cy = (row["top"] + row["bottom"]) / 2
            row_height = max(1, row["bottom"] - row["top"])
            if abs(cy - row_cy) <= max(block.height, row_height) * tolerance:
                target = row
                break
        if target is None:
            rows.append(
                {"top": block.top, "bottom": block.top + block.height, "blocks": [block]}
            )
        else:
            target["blocks"].append(block)
            target["top"] = min(target["top"], block.top)
            target["bottom"] = max(target["bottom"], block.top + block.height)

    result: list[dict] = []
    for row in rows:
        items = sorted(row["blocks"], key=lambda b: b.left)
        origin_left = items[0].origin_left
        origin_top = items[0].origin_top
        left = min(block.left for block in items)
        right = max(block.left + block.width for block in items)
        top, bottom = row["top"], row["bottom"]
        width, height = max(1, right - left), max(1, bottom - top)
        result.append(
            {
                "text": " ".join(block.text for block in items),
                "blocks": items,
                "bounds": [
                    origin_left + left,
                    origin_top + top,
                    width,
                    height,
                ],
            }
        )
    result.sort(key=lambda row: (row["bounds"][1], row["bounds"][0]))
    return result


def match_rows(
    blocks,
    text: str,
    *,
    context: str | None = None,
    min_score: float = 0.5,
    context_score: float = 0.75,
    max_results: int = 5,
) -> list[dict]:
    """Find the visual rows that contain ``text``.

    ``context`` narrows the result to rows that also contain that word. That is
    how a menu entry is told apart from an identical one from another app: two
    ``/rank`` commands, one whose row says ``Tatsu`` and one that does not.
    """
    needle = normalize(text)
    context_needle = normalize(context) if context else None
    candidates: list[dict] = []

    for row in group_rows(blocks):
        scored = [
            (match_score(needle, normalize(block.text), block.score), block)
            for block in row["blocks"]
        ]
        best_score, target = max(scored, key=lambda item: item[0])
        if best_score < min_score:
            continue
        if context_needle and not any(
            match_score(context_needle, normalize(block.text), block.score)
            >= context_score
            for block in row["blocks"]
        ):
            continue
        candidates.append(
            {
                "text": row["text"],
                "center": list(target.center),
                "bounds": row["bounds"],
                "match_score": round(best_score, 3),
                "context_matched": bool(context_needle),
                "blocks": row["blocks"],
            }
        )

    candidates.sort(key=lambda row: row["match_score"], reverse=True)
    return candidates[: max(1, max_results)]


def native_capture(ctx: Context, monitor: int, region: str | None) -> Capture:
    # max_width=0 disables downscaling: OCR needs the native pixels.
    return ctx.screen.capture(
        monitor=monitor, region=ops.parse_region(region), max_width=0
    )


def capture_frame(
    ctx: Context, monitor: int, region: str | None, *, fresh: bool = False
) -> tuple[Capture, bool]:
    """Capture a frame, reusing the last one for a moment unless ``fresh``.

    Returns ``(capture, cached)``. Input actions invalidate the cache, so a
    reused frame can only be older than the last thing this process did.
    """
    key = (id(ctx), monitor, region)
    if not fresh:
        cached = vision_cache.get_capture(key)
        if cached is not None:
            return cached, True  # type: ignore[return-value]
    capture = native_capture(ctx, monitor, region)
    vision_cache.set_capture(key, capture)
    return capture, False


def _read(
    ctx: Context,
    monitor: int,
    region: str | None,
    *,
    scale: float,
    grayscale: bool,
    enhance: bool,
    engine: str | None,
    fresh: bool = False,
):
    key = (id(ctx), monitor, region, scale, grayscale, enhance, engine)
    if not fresh:
        hit = vision_cache.get_blocks(key)
        if hit is not None:
            blocks, used = hit
            return blocks, used, True

    capture, _cached = capture_frame(ctx, monitor, region, fresh=fresh)
    image = decode_image(capture.data)
    blocks, used = recognize(
        image,
        origin=(capture.left, capture.top),
        scale=scale,
        grayscale=grayscale,
        enhance=enhance,
        engine=engine,
    )
    vision_cache.set_blocks(key, blocks, used)
    return blocks, used, False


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
    blocks, used, cached = _read(
        ctx,
        monitor,
        region,
        scale=scale,
        grayscale=grayscale,
        enhance=enhance,
        engine=engine,
    )
    items = [block.as_dict() for block in blocks if block.score >= min_score]
    return {"count": len(items), "engine": used, "cached": cached, "blocks": items}


def _public_rows(rows: list[dict]) -> list[dict]:
    """Drop the raw TextBlock objects before a row is serialized to a client."""
    return [
        {key: value for key, value in row.items() if key != "blocks"} for row in rows
    ]


def text_result(
    blocks,
    used: str,
    text: str,
    *,
    min_score: float = 0.5,
    max_results: int = 5,
    context: str | None = None,
    context_score: float = 0.75,
    cached: bool = False,
) -> dict:
    """Shape OCR blocks into the ``found / ambiguous / rows / matches`` reply.

    Shared by ``find_text`` and ``wait_for_text`` so both report the same
    information. ``ambiguous`` is true when the label appears on more than one
    visual row: the caller must narrow it down, not guess.
    """
    needle = normalize(text)
    rows = match_rows(
        blocks,
        text,
        context=context,
        min_score=min_score,
        context_score=context_score,
        max_results=max_results,
    )

    matches: list[dict] = []
    if context:
        for row in rows:
            for block in row["blocks"]:
                score = match_score(needle, normalize(block.text), block.score)
                if score < min_score:
                    continue
                entry = block.as_dict()
                entry["match_score"] = round(score, 3)
                entry["row_text"] = row["text"]
                matches.append(entry)
        matches.sort(key=lambda item: item["match_score"], reverse=True)
        matches = matches[: max(1, max_results)]
    else:
        scored: list[tuple[float, object]] = []
        for block in blocks:
            score = match_score(needle, normalize(block.text), block.score)
            if score >= min_score:
                scored.append((score, block))
        scored.sort(key=lambda item: item[0], reverse=True)
        for score, block in scored[: max(1, max_results)]:
            entry = block.as_dict()
            entry["match_score"] = round(score, 3)
            matches.append(entry)

    return {
        "found": bool(matches),
        "count": len(matches),
        "engine": used,
        "cached": cached,
        "ambiguous": len(rows) > 1,
        "matches": matches,
        "rows": _public_rows(rows),
    }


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
    context: str | None = None,
    context_score: float = 0.75,
) -> dict:
    """Ungated text search, for polling loops. Never writes an audit entry.

    ``rows`` summarises the visual lines that matched and ``ambiguous`` is true
    when the matches span several lines. That is the signal a caller needs
    before clicking: two menu entries with the same label are not a reason to
    guess. Pass ``context`` to keep only rows that also contain that word.
    """
    blocks, used, cached = _read(
        ctx,
        monitor,
        region,
        scale=scale,
        grayscale=False,
        enhance=enhance,
        engine=engine,
    )
    return text_result(
        blocks,
        used,
        text,
        min_score=min_score,
        max_results=max_results,
        context=context,
        context_score=context_score,
        cached=cached,
    )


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
    context: str | None = None,
    context_score: float = 0.75,
) -> dict:
    ctx.security.require(
        tool="find_text",
        scope="read",
        risk=Risk.SAFE,
        summary=f"find text '{text}'",
        args={"text": text, "context": context},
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
        context=context,
        context_score=context_score,
    )


def pick_text(
    ctx: Context,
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
    """List the candidate rows for ``text`` and say whether they are ambiguous.

    Use this before clicking a menu entry: if two entries share a label, pass
    ``context`` with the app/bot name shown on the same row.
    """
    ctx.security.require(
        tool="pick_text",
        scope="read",
        risk=Risk.SAFE,
        summary=f"pick text '{text}' context={context}",
        args={"text": text, "context": context},
    )
    result = find_text_raw(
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
    )
    return {
        "found": result["found"],
        "count": len(result["rows"]),
        "ambiguous": result["ambiguous"],
        "engine": result["engine"],
        "cached": result.get("cached", False),
        "rows": result["rows"],
    }


# --------------------------------------------------------------------------
# template matching
# --------------------------------------------------------------------------
def _template(template_path: str):
    path = Path(template_path).expanduser()
    if not path.is_file():
        raise FileNotFoundError(f"template not found: {path}")
    return decode_image(path.read_bytes())


def image_result(
    image,
    template_path: str,
    *,
    threshold: float = 0.8,
    max_results: int = 5,
    origin: tuple[int, int] = (0, 0),
    cached: bool = False,
) -> dict:
    """Match a template against an already-captured frame."""
    template = _template(template_path)
    matches = match_template(
        image,
        template,
        threshold=threshold,
        max_results=max_results,
        origin=origin,
    )
    return {
        "found": bool(matches),
        "count": len(matches),
        "ambiguous": len(matches) > 1,
        "cached": cached,
        "matches": [match.as_dict() for match in matches],
    }


def find_image_raw(
    ctx: Context,
    template_path: str,
    monitor: int = 0,
    region: str | None = None,
    threshold: float = 0.8,
    max_results: int = 5,
    *,
    fresh: bool = False,
) -> dict:
    """Ungated template match, for polling loops.

    ``ambiguous`` is true when the template appears in more than one place
    (three identical close buttons, a repeated icon). Clicking "the first one"
    is then a guess, so the caller gets every match instead.
    """
    capture, cached = capture_frame(ctx, monitor, region, fresh=fresh)
    image = decode_image(capture.data)
    return image_result(
        image,
        template_path,
        threshold=threshold,
        max_results=max_results,
        origin=(capture.left, capture.top),
        cached=cached,
    )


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
    context: str | None = None,
    context_score: float = 0.75,
    index: int | None = None,
    require_unique: bool = True,
    on_ambiguous: str = "refuse",
    expect_text: str | None = None,
    timeout_s: float = 10.0,
) -> dict:
    """Click the best match, or refuse when several rows look equally valid.

    ``context`` keeps only rows that also contain that word (for example the
    bot name next to a slash command). ``require_unique`` (default on) returns
    the candidates instead of guessing when more than one row matches; pass
    ``False`` only when any match is genuinely acceptable.

    ``on_ambiguous="ask"`` returns a ``needs_choice`` payload with a question
    and one option per row, so a caller with a human in the loop can ask.
    ``expect_text`` verifies the result of the click in the same call.
    """
    if on_ambiguous not in {"refuse", "ask"}:
        raise ValueError("on_ambiguous must be 'refuse' or 'ask'")
    result = find_text(
        ctx,
        text,
        monitor=monitor,
        region=region,
        min_score=min_score,
        max_results=5,
        scale=scale,
        engine=engine,
        context=context,
        context_score=context_score,
    )
    rows = result.get("rows") or []
    if not result["found"] or not rows:
        return {
            "clicked": False,
            "found": False,
            "reason": f"text '{text}' not found on screen",
            "ambiguous": False,
        }
    if index is not None:
        if not 0 <= index < len(rows):
            return {
                "clicked": False,
                "found": True,
                "ambiguous": bool(result.get("ambiguous")),
                "reason": f"index {index} is out of range ({len(rows)} rows)",
                "candidates": rows,
            }
        chosen = rows[index]
    elif require_unique and result.get("ambiguous"):
        if on_ambiguous == "ask":
            return {
                "clicked": False,
                **needs_choice(
                    f"Several rows match '{text}'. Which one should I click?",
                    "text",
                    rows,
                ),
            }
        return {
            "clicked": False,
            "found": True,
            "ambiguous": True,
            "candidates": rows,
            "hint": "Several rows match. Add context= (a word on the same row) or index=N, "
            "or pass require_unique=False if any match is acceptable.",
        }
    else:
        chosen = rows[0]

    x, y = chosen["center"]
    ops.mouse_click(ctx, x, y, button=button, clicks=clicks)
    reply = {
        "clicked": True,
        "found": True,
        "at": [x, y],
        "ambiguous": bool(result.get("ambiguous")),
        "candidates": rows,
        "row_text": chosen["text"],
        "bounds": chosen["bounds"],
    }
    if expect_text:
        reply["verification"] = _verify(ctx, expect_text, monitor, timeout_s)
        reply["verified"] = reply["verification"]["satisfied"]
        if not reply["verified"]:
            reply["hint"] = (
                f"Clicked, but '{expect_text}' did not appear within {timeout_s:g}s."
            )
    return reply


def _verify(
    ctx: Context,
    expect_text: str,
    monitor: int,
    timeout_s: float,
) -> dict:
    """Wait for the clicked result, so one call proves the action worked.

    The result usually appears outside the region that was searched for the
    target, so verification looks at the whole monitor.
    """
    from .ops_wait import wait_for_text as _wait_for_text

    observed = _wait_for_text(
        ctx,
        expect_text,
        monitor=monitor,
        timeout_s=timeout_s,
    )
    return {
        "expect_text": expect_text,
        "satisfied": bool(observed.get("satisfied")),
        "elapsed_s": observed.get("elapsed_s"),
        "attempts": observed.get("attempts"),
        "ocr_runs": observed.get("ocr_runs"),
    }


def click_image(
    ctx: Context,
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
) -> dict:
    """Click a template match, refusing when the template appears twice.

    The same rule as ``click_text``: a repeated icon is not a reason to pick
    one at random. ``index`` chooses a candidate returned by ``find_image``.
    ``on_ambiguous="ask"`` returns a question with one option per match.
    """
    if on_ambiguous not in {"refuse", "ask"}:
        raise ValueError("on_ambiguous must be 'refuse' or 'ask'")
    result = find_image(
        ctx,
        template_path,
        monitor=monitor,
        region=region,
        threshold=threshold,
        max_results=max_results,
    )
    matches = result.get("matches") or []
    if not matches:
        return {
            "clicked": False,
            "found": False,
            "reason": f"template '{template_path}' not found",
            "ambiguous": False,
        }
    if index is not None:
        if not 0 <= index < len(matches):
            return {
                "clicked": False,
                "found": True,
                "ambiguous": bool(result.get("ambiguous")),
                "reason": f"index {index} is out of range ({len(matches)} matches)",
                "candidates": matches,
            }
        chosen = matches[index]
    elif require_unique and result.get("ambiguous"):
        if on_ambiguous == "ask":
            return {
                "clicked": False,
                **needs_choice(
                    f"The image matches {len(matches)} places. Which one should I click?",
                    "image",
                    matches,
                ),
            }
        return {
            "clicked": False,
            "found": True,
            "ambiguous": True,
            "candidates": matches,
            "hint": "The template matches several places. Narrow region=, pass index=N, "
            "or set require_unique=False if any match is acceptable.",
        }
    else:
        chosen = matches[0]

    x, y = chosen["center"]
    ops.mouse_click(ctx, x, y, button=button)
    reply = {
        "clicked": True,
        "found": True,
        "at": [x, y],
        "ambiguous": bool(result.get("ambiguous")),
        "candidates": matches,
        "bounds": chosen["bounds"],
        "score": chosen["score"],
    }
    if expect_text:
        reply["verification"] = _verify(ctx, expect_text, monitor, timeout_s)
        reply["verified"] = reply["verification"]["satisfied"]
        if not reply["verified"]:
            reply["hint"] = (
                f"Clicked, but '{expect_text}' did not appear within {timeout_s:g}s."
            )
    return reply
