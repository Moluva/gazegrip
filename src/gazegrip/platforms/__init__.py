"""Backend implementations, selected per platform in ``core.context``."""

from __future__ import annotations

from .base import Capture, Display, Window
from .capture_mss import MssScreen
from .clipboard import SystemClipboard
from .input_pynput import PynputPointer

__all__ = [
    "Capture",
    "Display",
    "Window",
    "MssScreen",
    "PynputPointer",
    "SystemClipboard",
]
