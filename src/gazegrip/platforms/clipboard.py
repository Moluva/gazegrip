"""Clipboard access: tkinter first, platform CLI tools as a fallback."""

from __future__ import annotations

import shutil
import subprocess
import sys


def _run(command: list[str], *, input_text: str | None = None) -> str:
    completed = subprocess.run(
        command,
        input=input_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=15,
    )
    return completed.stdout


class SystemClipboard:
    def __init__(self) -> None:
        self._tk_ok = True

    # -- public API -------------------------------------------------------
    def read(self) -> str:
        if self._tk_ok:
            value = self._tk_read()
            if value is not None:
                return value
            self._tk_ok = False
        return self._read_fallback()

    def write(self, text: str) -> None:
        if self._tk_ok:
            if self._tk_write(text):
                return
            self._tk_ok = False
        self._write_fallback(text)

    # -- tkinter backend --------------------------------------------------
    @staticmethod
    def _tk_read() -> str | None:
        try:
            import tkinter as tk
        except Exception:
            return None
        try:
            root = tk.Tk()
        except Exception:
            return None
        try:
            root.withdraw()
            root.update()
            try:
                return root.clipboard_get()
            except tk.TclError:
                return ""
        finally:
            try:
                root.destroy()
            except Exception:
                pass

    @staticmethod
    def _tk_write(text: str) -> bool:
        try:
            import tkinter as tk
        except Exception:
            return False
        try:
            root = tk.Tk()
        except Exception:
            return False
        try:
            root.withdraw()
            root.update()
            root.clipboard_clear()
            root.clipboard_append(text)
            root.update()
            return True
        except Exception:
            return False
        finally:
            try:
                root.destroy()
            except Exception:
                pass

    # -- subprocess fallback ----------------------------------------------
    @staticmethod
    def _read_fallback() -> str:
        try:
            if sys.platform == "win32":
                return _run(
                    ["powershell", "-NoProfile", "-NonInteractive", "-Command", "Get-Clipboard -Raw"]
                )
            if sys.platform == "darwin":
                return _run(["pbpaste"])
            if shutil.which("wl-paste"):
                return _run(["wl-paste", "--no-newline"])
            if shutil.which("xclip"):
                return _run(["xclip", "-selection", "clipboard", "-o"])
            if shutil.which("xsel"):
                return _run(["xsel", "--clipboard", "--output"])
        except Exception:
            return ""
        return ""

    @staticmethod
    def _write_fallback(text: str) -> None:
        if sys.platform == "win32":
            _run(
                [
                    "powershell",
                    "-NoProfile",
                    "-NonInteractive",
                    "-Command",
                    "[Console]::InputEncoding=[Text.Encoding]::UTF8; Set-Clipboard -Value ([Console]::In.ReadToEnd())",
                ],
                input_text=text,
            )
            return
        if sys.platform == "darwin":
            _run(["pbcopy"], input_text=text)
            return
        if shutil.which("wl-copy"):
            _run(["wl-copy"], input_text=text)
            return
        if shutil.which("xclip"):
            _run(["xclip", "-selection", "clipboard"], input_text=text)
            return
        if shutil.which("xsel"):
            _run(["xsel", "--clipboard", "--input"], input_text=text)
            return
        raise RuntimeError("no clipboard backend available (install wl-clipboard or xclip)")
