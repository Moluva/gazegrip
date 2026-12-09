"""Platform-agnostic interfaces and value types.

Every concrete backend lives in this package and implements one of these
protocols. Nothing above this layer knows about win32 / Quartz / X11.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Display:
    index: int
    left: int
    top: int
    width: int
    height: int
    primary: bool = False

    def as_dict(self) -> dict:
        return {
            "index": self.index,
            "left": self.left,
            "top": self.top,
            "width": self.width,
            "height": self.height,
            "primary": self.primary,
        }


@dataclass(frozen=True)
class Capture:
    data: bytes
    mime: str
    width: int
    height: int
    left: int
    top: int
    scale: float  # captured_pixels / source_pixels
    saved: str | None = None  # path, when the caller asked to write it to disk

    def meta(self) -> dict:
        meta = {
            "mime": self.mime,
            "width": self.width,
            "height": self.height,
            "left": self.left,
            "top": self.top,
            "scale": round(self.scale, 4),
            "bytes": len(self.data),
        }
        if self.saved:
            meta["saved"] = self.saved
        return meta


@dataclass(frozen=True)
class Window:
    handle: int
    title: str
    process: str
    left: int
    top: int
    width: int
    height: int
    minimized: bool = False
    focused: bool = False

    def as_dict(self) -> dict:
        return {
            "handle": self.handle,
            "title": self.title,
            "process": self.process,
            "left": self.left,
            "top": self.top,
            "width": self.width,
            "height": self.height,
            "minimized": self.minimized,
            "focused": self.focused,
        }


class Screen(Protocol):
    def displays(self) -> list[Display]: ...

    def capture(
        self,
        *,
        monitor: int = 0,
        region: tuple[int, int, int, int] | None = None,
        max_width: int | None = None,
        mime: str = "image/png",
    ) -> Capture: ...


class Pointer(Protocol):
    def position(self) -> tuple[int, int]: ...

    def move(self, x: int, y: int, duration_ms: int = 0) -> None: ...

    def click(
        self,
        x: int | None,
        y: int | None,
        button: str = "left",
        clicks: int = 1,
        interval_ms: int = 100,
    ) -> None: ...

    def drag(
        self,
        x1: int,
        y1: int,
        x2: int,
        y2: int,
        button: str = "left",
        duration_ms: int = 300,
    ) -> None: ...

    def scroll(
        self, dx: int, dy: int, x: int | None = None, y: int | None = None
    ) -> None: ...

    def type(self, text: str, interval_ms: int = 0) -> None: ...

    def press(self, combo: str) -> None: ...


class WindowManager(Protocol):
    def list(self) -> list[Window]: ...

    def focus(self, query: str) -> Window | None: ...


class Clipboard(Protocol):
    def read(self) -> str: ...

    def write(self, text: str) -> None: ...
