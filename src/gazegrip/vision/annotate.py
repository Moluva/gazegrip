"""Draw OCR / accessibility overlays on a screenshot.

An annotated screenshot answers two questions at once: *did the right text get
recognized?* and *where exactly will a click land?* A human (or a vision-capable
model) can verify an automation step instead of trusting coordinates blindly.
"""

from __future__ import annotations

_PALETTE = [
    (0, 200, 255),
    (120, 255, 120),
    (255, 170, 60),
    (200, 120, 255),
    (90, 220, 255),
    (255, 120, 200),
]

_FONT = None


def _font():
    global _FONT
    if _FONT is None:
        import cv2

        _FONT = cv2.FONT_HERSHEY_SIMPLEX
    return _FONT


def _label(value: str, limit: int = 42) -> str:
    value = " ".join(str(value).split())
    return value if len(value) <= limit else value[: limit - 1] + "…"


def _draw_box(canvas, box, color, tag: str) -> None:  # noqa: ANN001
    import cv2

    left, top, width, height = box
    x1, y1 = int(left), int(top)
    x2, y2 = x1 + max(1, int(width)), y1 + max(1, int(height))

    cv2.rectangle(canvas, (x1, y1), (x2, y2), color, 2)

    if not tag:
        return
    scale, thickness = 0.42, 1
    (text_w, text_h), baseline = cv2.getTextSize(tag, _font(), scale, thickness)
    tag_h = text_h + baseline + 6
    tag_y1 = y1 - tag_h if y1 - tag_h >= 0 else y2
    tag_x2 = min(canvas.shape[1], x1 + text_w + 8)
    cv2.rectangle(canvas, (x1, tag_y1), (tag_x2, tag_y1 + tag_h), color, -1)
    cv2.putText(
        canvas,
        tag,
        (x1 + 4, tag_y1 + text_h + 2),
        _font(),
        scale,
        (20, 20, 24),
        thickness,
        cv2.LINE_AA,
    )


def annotate(
    image_bgr,
    *,
    origin: tuple[int, int] = (0, 0),
    blocks=None,
    elements=None,
    window=None,
    caption: str | None = None,
):
    """Return a copy of the image with numbered boxes drawn on it.

    ``blocks`` are :class:`gazegrip.vision.TextBlock` objects (absolute
    coordinates), ``elements`` are accessibility ``Element`` objects, and
    ``window`` is a window dict/object with left/top/width/height. ``origin``
    is the capture origin, used to convert absolute coordinates to pixels.
    """
    import cv2

    canvas = image_bgr.copy()
    ox, oy = int(origin[0]), int(origin[1])

    items: list[tuple[int, int, int, int, str]] = []
    if blocks:
        for block in blocks:
            left = getattr(block, "origin_left", 0) + block.left
            top = getattr(block, "origin_top", 0) + block.top
            items.append((left, top, block.width, block.height, block.text))
    elif elements:
        for element in elements:
            items.append(
                (element.left, element.top, element.width, element.height, element.name)
            )

    if window is not None:
        left = int(getattr(window, "left", 0) or 0)
        top = int(getattr(window, "top", 0) or 0)
        width = int(getattr(window, "width", 0) or 0)
        height = int(getattr(window, "height", 0) or 0)
        if width > 0 and height > 0:
            cv2.rectangle(
                canvas,
                (left - ox, top - oy),
                (left - ox + width, top - oy + height),
                (80, 80, 255),
                3,
            )
            title = _label(getattr(window, "title", "") or "window", 52)
            if title:
                cv2.putText(
                    canvas,
                    title,
                    (left - ox + 6, top - oy + 22),
                    _font(),
                    0.5,
                    (80, 80, 255),
                    2,
                    cv2.LINE_AA,
                )

    for index, (left, top, width, height, label) in enumerate(items, 1):
        color = _PALETTE[(index - 1) % len(_PALETTE)]
        box = (left - ox, top - oy, width, height)
        _draw_box(canvas, box, color, f"{index}  {_label(label)}")

    text = caption
    if text is None:
        kind = "elements" if elements else "text blocks"
        text = f"gazegrip · {len(items)} {kind}"
    if text:
        scale, thickness = 0.5, 1
        (text_w, text_h), baseline = cv2.getTextSize(text, _font(), scale, thickness)
        pad = 8
        y1 = canvas.shape[0] - (text_h + baseline + 2 * pad) - 6
        cv2.rectangle(
            canvas,
            (8, y1),
            (8 + text_w + 2 * pad, y1 + text_h + baseline + 2 * pad),
            (20, 20, 24),
            -1,
        )
        cv2.putText(
            canvas,
            text,
            (8 + pad, y1 + pad + text_h),
            _font(),
            scale,
            (235, 235, 235),
            thickness,
            cv2.LINE_AA,
        )

    return canvas
