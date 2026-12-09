"""macOS backends. Window listing uses Quartz when pyobjc is installed."""

from __future__ import annotations

import shutil
import subprocess

from .base import Window


class MacWindowManager:
    def _quartz(self):
        try:
            from Quartz import (  # type: ignore
                CGWindowListCopyWindowInfo,
                kCGNullWindowID,
                kCGWindowListOptionOnScreenOnly,
            )

            return (
                CGWindowListCopyWindowInfo,
                kCGWindowListOptionOnScreenOnly,
                kCGNullWindowID,
            )
        except Exception:
            return None

    def list(self) -> list[Window]:
        quartz = self._quartz()
        if quartz is None:
            return []
        copy_info, option, null_id = quartz
        try:
            raw = copy_info(option, null_id) or []
        except Exception:
            return []

        windows: list[Window] = []
        for item in raw:
            try:
                layer = int(item.get("kCGWindowLayer", 0))
                if layer != 0:  # 0 = normal application windows
                    continue
                bounds = item.get("kCGWindowBounds") or {}
                width = int(bounds.get("Width", 0))
                height = int(bounds.get("Height", 0))
                if width <= 0 or height <= 0:
                    continue
                title = str(item.get("kCGWindowName") or "").strip()
                owner = str(item.get("kCGWindowOwnerName") or "").strip()
                if not title and not owner:
                    continue
                windows.append(
                    Window(
                        handle=int(item.get("kCGWindowNumber", 0)),
                        title=title or owner,
                        process=owner,
                        left=int(bounds.get("X", 0)),
                        top=int(bounds.get("Y", 0)),
                        width=width,
                        height=height,
                        minimized=False,
                        focused=False,
                    )
                )
            except Exception:
                continue
        return windows

    def focus(self, query: str) -> Window | None:
        needle = query.strip().lower()
        if not needle:
            return None
        match = next(
            (w for w in self.list() if needle in w.title.lower() or needle in w.process.lower()),
            None,
        )
        if match is None:
            return None
        if shutil.which("osascript"):
            subprocess.run(
                ["osascript", "-e", f'tell application "{match.process}" to activate'],
                capture_output=True,
                timeout=10,
            )
        return match
