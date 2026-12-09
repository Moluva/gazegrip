"""Wire the platform backends together into a single runtime context.

Backend imports are deferred to :func:`build_context` so importing the core or
running unit tests never touches a display server (pynput fails headless).
"""

from __future__ import annotations

import sys
from dataclasses import dataclass

from ..audit import AuditLog
from ..config import Config, load_config
from ..platforms.base import Clipboard, Pointer, Screen, WindowManager
from ..security import Security


@dataclass
class Context:
    config: Config
    security: Security
    audit: AuditLog
    screen: Screen
    pointer: Pointer
    windows: WindowManager
    clipboard: Clipboard
    accessibility: object


def _build_screen(config: Config) -> Screen:
    from ..platforms.capture_mss import MssScreen

    return MssScreen(default_max_width=config.max_capture_width)


def _build_pointer() -> Pointer:
    from ..platforms.input_pynput import PynputPointer

    return PynputPointer()


def _build_clipboard() -> Clipboard:
    from ..platforms.clipboard import SystemClipboard

    return SystemClipboard()


def _build_window_manager() -> WindowManager:
    if sys.platform == "win32":
        from ..platforms.windows import WindowsWindowManager, enable_dpi_awareness

        enable_dpi_awareness()
        return WindowsWindowManager()
    if sys.platform == "darwin":
        from ..platforms.macos import MacWindowManager

        return MacWindowManager()
    from ..platforms.linux import LinuxWindowManager

    return LinuxWindowManager()


def _build_accessibility():
    if sys.platform == "win32":
        try:
            import uiautomation  # noqa: F401

            from ..platforms.uia_windows import WindowsAccessibility

            return WindowsAccessibility()
        except Exception:
            from ..platforms.accessibility import UnavailableAccessibility

            return UnavailableAccessibility()
    from ..platforms.accessibility import UnavailableAccessibility

    return UnavailableAccessibility()


def build_context(config: Config | None = None) -> Context:
    cfg = config or load_config()
    cfg.home.mkdir(parents=True, exist_ok=True)

    audit = AuditLog(cfg.home / "audit.jsonl", redact=cfg.redact, enabled=cfg.audit)
    security = Security(cfg, audit)

    return Context(
        config=cfg,
        security=security,
        audit=audit,
        screen=_build_screen(cfg),
        pointer=_build_pointer(),
        windows=_build_window_manager(),
        clipboard=_build_clipboard(),
        accessibility=_build_accessibility(),
    )
