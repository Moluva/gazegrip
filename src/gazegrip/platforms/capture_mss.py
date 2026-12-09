"""Screen capture via ``mss`` (fast, cross-platform, no heavy deps)."""

from __future__ import annotations

import io

import mss
from PIL import Image

from .base import Capture, Display


class MssScreen:
    def __init__(self, default_max_width: int = 1920) -> None:
        self.default_max_width = default_max_width

    def _monitors(self) -> list[dict]:
        with mss.mss() as sct:
            return [dict(m) for m in sct.monitors]

    def displays(self) -> list[Display]:
        monitors = self._monitors()
        result: list[Display] = []
        for index, mon in enumerate(monitors):
            # mss index 0 is the union of all screens; 1..N are physical displays.
            result.append(
                Display(
                    index=index,
                    left=mon["left"],
                    top=mon["top"],
                    width=mon["width"],
                    height=mon["height"],
                    primary=(index == 1),
                )
            )
        return result

    def capture(
        self,
        *,
        monitor: int = 0,
        region: tuple[int, int, int, int] | None = None,
        max_width: int | None = None,
        mime: str = "image/png",
    ) -> Capture:
        limit = self.default_max_width if max_width is None else max_width

        with mss.mss() as sct:
            monitors = sct.monitors
            if region is not None:
                x, y, w, h = region
                if w <= 0 or h <= 0:
                    raise ValueError("region width and height must be positive")
                bbox = {"left": int(x), "top": int(y), "width": int(w), "height": int(h)}
            else:
                if monitor < 0 or monitor >= len(monitors):
                    raise ValueError(
                        f"monitor out of range: {monitor} (valid: 0..{len(monitors) - 1})"
                    )
                bbox = dict(monitors[monitor])
            shot = sct.grab(bbox)

        image = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
        source_width = image.width
        scale = 1.0
        if limit and source_width > limit:
            scale = limit / source_width
            image = image.resize(
                (limit, max(1, round(image.height * scale))), Image.LANCZOS
            )

        buffer = io.BytesIO()
        if mime == "image/jpeg":
            image.save(buffer, "JPEG", quality=80, optimize=True)
        else:
            image.save(buffer, "PNG", compress_level=6)

        return Capture(
            data=buffer.getvalue(),
            mime=mime,
            width=image.width,
            height=image.height,
            left=int(bbox["left"]),
            top=int(bbox["top"]),
            scale=scale,
        )
