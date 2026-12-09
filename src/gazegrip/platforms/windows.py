"""Windows backends: DPI awareness and window management via Win32."""

from __future__ import annotations

import ctypes
import os
from ctypes import wintypes

from .base import Window

_user32 = ctypes.WinDLL("user32", use_last_error=True)
_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

try:
    _dwmapi = ctypes.WinDLL("dwmapi")
except OSError:  # pragma: no cover - extremely old Windows
    _dwmapi = None

_WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_SW_SHOW = 5
_SW_RESTORE = 9
_DWMWA_CLOAKED = 14
_VK_MENU = 0x12
_KEYEVENTF_KEYUP = 0x0002

_user32.GetForegroundWindow.restype = wintypes.HWND
_user32.SetForegroundWindow.argtypes = [wintypes.HWND]
_user32.SetForegroundWindow.restype = wintypes.BOOL
_user32.BringWindowToTop.argtypes = [wintypes.HWND]
_user32.BringWindowToTop.restype = wintypes.BOOL
_user32.SetFocus.argtypes = [wintypes.HWND]
_user32.SetFocus.restype = wintypes.HWND
_user32.AttachThreadInput.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL]
_user32.AttachThreadInput.restype = wintypes.BOOL
_user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
_user32.GetWindowThreadProcessId.restype = wintypes.DWORD


def _force_foreground(hwnd: int) -> bool:
    """Best-effort foreground switch.

    Windows blocks SetForegroundWindow for background processes. Attaching to
    the current foreground thread lifts that restriction; an ALT tap is the
    documented fallback.
    """
    if _user32.IsIconic(hwnd):
        _user32.ShowWindow(hwnd, _SW_RESTORE)
    if _user32.GetForegroundWindow() == hwnd:
        return True

    foreground = _user32.GetForegroundWindow()
    current_thread = _kernel32.GetCurrentThreadId()
    foreground_thread = (
        _user32.GetWindowThreadProcessId(foreground, None) if foreground else 0
    )

    attached = False
    if foreground_thread and foreground_thread != current_thread:
        attached = bool(_user32.AttachThreadInput(foreground_thread, current_thread, True))
    try:
        _user32.BringWindowToTop(hwnd)
        _user32.SetForegroundWindow(hwnd)
        _user32.SetFocus(hwnd)
    finally:
        if attached:
            _user32.AttachThreadInput(foreground_thread, current_thread, False)

    if _user32.GetForegroundWindow() == hwnd:
        return True

    # Last resort: a synthetic ALT keypress clears the foreground lock.
    _user32.keybd_event(_VK_MENU, 0, 0, 0)
    _user32.keybd_event(_VK_MENU, 0, _KEYEVENTF_KEYUP, 0)
    _user32.SetForegroundWindow(hwnd)
    return _user32.GetForegroundWindow() == hwnd


def enable_dpi_awareness() -> None:
    """Make this process per-monitor DPI aware.

    Without this, mss reports scaled-down coordinates while the mouse API uses
    physical pixels, and every click lands in the wrong place on high-DPI
    displays.
    """
    try:
        # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = -4
        _user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        return
    except Exception:
        pass
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
        return
    except Exception:
        pass
    try:
        _user32.SetProcessDPIAware()
    except Exception:
        pass


def _is_cloaked(hwnd: int) -> bool:
    if _dwmapi is None:
        return False
    try:
        cloaked = wintypes.DWORD()
        result = _dwmapi.DwmGetWindowAttribute(
            wintypes.HWND(hwnd),
            _DWMWA_CLOAKED,
            ctypes.byref(cloaked),
            ctypes.sizeof(cloaked),
        )
        return result == 0 and cloaked.value != 0
    except Exception:
        return False


def _process_name(pid: int) -> str:
    handle = _kernel32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return ""
    try:
        buffer = ctypes.create_unicode_buffer(1024)
        size = wintypes.DWORD(len(buffer))
        if _kernel32.QueryFullProcessImageNameW(
            handle, 0, buffer, ctypes.byref(size)
        ):
            return os.path.basename(buffer.value)
        return ""
    except Exception:
        return ""
    finally:
        _kernel32.CloseHandle(handle)


class WindowsWindowManager:
    def _describe(self, hwnd: int) -> Window | None:
        length = _user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return None
        title_buffer = ctypes.create_unicode_buffer(length + 1)
        _user32.GetWindowTextW(hwnd, title_buffer, length + 1)
        title = title_buffer.value
        if not title.strip():
            return None

        rect = wintypes.RECT()
        if not _user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return None

        pid = wintypes.DWORD()
        _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))

        return Window(
            handle=int(hwnd),
            title=title,
            process=_process_name(int(pid.value)),
            left=int(rect.left),
            top=int(rect.top),
            width=int(rect.right - rect.left),
            height=int(rect.bottom - rect.top),
            minimized=bool(_user32.IsIconic(hwnd)),
            focused=_user32.GetForegroundWindow() == hwnd,
        )

    def list(self) -> list[Window]:
        windows: list[Window] = []

        def callback(hwnd, _lparam):
            if not _user32.IsWindowVisible(hwnd):
                return True
            if _is_cloaked(hwnd):
                return True
            described = self._describe(hwnd)
            if described is not None:
                windows.append(described)
            return True

        _user32.EnumWindows(_WNDENUMPROC(callback), 0)
        windows.sort(key=lambda w: (not w.focused, w.title.lower()))
        return windows

    def focus(self, query: str) -> Window | None:
        needle = query.strip().lower()
        if not needle:
            return None

        candidates = self.list()
        match = next(
            (w for w in candidates if needle in w.title.lower()), None
        ) or next((w for w in candidates if needle in w.process.lower()), None)

        if match is None:
            return None

        hwnd = match.handle
        if match.minimized:
            _user32.ShowWindow(hwnd, _SW_RESTORE)
        else:
            _user32.ShowWindow(hwnd, _SW_SHOW)
        _force_foreground(hwnd)
        return self._describe(hwnd) or match
