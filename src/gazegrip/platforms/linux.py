"""Linux backends. Window management prefers wmctrl, then xdotool."""

from __future__ import annotations

import shutil
import subprocess

from .base import Window


class LinuxWindowManager:
    def list(self) -> list[Window]:
        if shutil.which("wmctrl"):
            return self._via_wmctrl()
        if shutil.which("xdotool"):
            return self._via_xdotool()
        return []

    def _via_wmctrl(self) -> list[Window]:
        try:
            output = subprocess.run(
                ["wmctrl", "-lGp"],
                capture_output=True,
                text=True,
                timeout=10,
            ).stdout
        except Exception:
            return []

        windows: list[Window] = []
        for line in output.splitlines():
            parts = line.split(None, 7)
            if len(parts) < 8:
                continue
            handle_hex, _desktop, pid, x, y, w, h, title = parts
            try:
                windows.append(
                    Window(
                        handle=int(handle_hex, 16),
                        title=title.strip(),
                        process=f"pid:{pid}",
                        left=int(x),
                        top=int(y),
                        width=int(w),
                        height=int(h),
                    )
                )
            except ValueError:
                continue
        return windows

    def _via_xdotool(self) -> list[Window]:
        try:
            ids = subprocess.run(
                ["xdotool", "search", "--onlyvisible", "--name", "."],
                capture_output=True,
                text=True,
                timeout=10,
            ).stdout.split()
        except Exception:
            return []

        windows: list[Window] = []
        for raw in ids:
            try:
                wid = int(raw)
                name = subprocess.run(
                    ["xdotool", "getwindowname", str(wid)],
                    capture_output=True,
                    text=True,
                    timeout=5,
                ).stdout.strip()
                geometry = subprocess.run(
                    ["xdotool", "getwindowgeometry", "--shell", str(wid)],
                    capture_output=True,
                    text=True,
                    timeout=5,
                ).stdout
                values = {}
                for line in geometry.splitlines():
                    if "=" in line:
                        key, _, value = line.partition("=")
                        values[key.strip()] = value.strip()
                windows.append(
                    Window(
                        handle=wid,
                        title=name or f"window {wid}",
                        process="",
                        left=int(values.get("X", 0)),
                        top=int(values.get("Y", 0)),
                        width=int(values.get("WIDTH", 0)),
                        height=int(values.get("HEIGHT", 0)),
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
        if shutil.which("wmctrl"):
            subprocess.run(
                ["wmctrl", "-i", "-a", hex(match.handle)],
                capture_output=True,
                timeout=10,
            )
        elif shutil.which("xdotool"):
            subprocess.run(
                ["xdotool", "windowactivate", str(match.handle)],
                capture_output=True,
                timeout=10,
            )
        return match
