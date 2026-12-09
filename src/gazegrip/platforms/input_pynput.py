"""Mouse and keyboard control via ``pynput``."""

from __future__ import annotations

import time

# pynput imports touch the display server, so keep them lazy: the server must
# still start (and report capabilities) on a headless machine.
_MODIFIERS = {
    "ctrl": "ctrl",
    "control": "ctrl",
    "alt": "alt",
    "shift": "shift",
    "win": "cmd",
    "cmd": "cmd",
    "meta": "cmd",
    "super": "cmd",
}

_SPECIAL = {
    "enter": "enter",
    "return": "enter",
    "tab": "tab",
    "escape": "esc",
    "esc": "esc",
    "space": "space",
    "backspace": "backspace",
    "delete": "delete",
    "del": "delete",
    "insert": "insert",
    "home": "home",
    "end": "end",
    "pageup": "page_up",
    "pagedown": "page_down",
    "up": "up",
    "down": "down",
    "left": "left",
    "right": "right",
}

_BUTTONS = {"left", "right", "middle"}


class PynputPointer:
    def __init__(self) -> None:
        self._mouse = None
        self._keyboard = None
        self._key = None

    # -- lazy controllers -------------------------------------------------
    @property
    def mouse(self):
        if self._mouse is None:
            from pynput.mouse import Controller

            self._mouse = Controller()
        return self._mouse

    @property
    def keyboard(self):
        if self._keyboard is None:
            from pynput.keyboard import Controller

            self._keyboard = Controller()
        return self._keyboard

    @property
    def key(self):
        if self._key is None:
            from pynput.keyboard import Key

            self._key = Key
        return self._key

    # -- pointer ----------------------------------------------------------
    def position(self) -> tuple[int, int]:
        x, y = self.mouse.position
        return int(x), int(y)

    def move(self, x: int, y: int, duration_ms: int = 0) -> None:
        if duration_ms <= 0:
            self.mouse.position = (int(x), int(y))
            return
        start_x, start_y = self.mouse.position
        steps = max(1, duration_ms // 16)
        for step in range(1, steps + 1):
            t = step / steps
            self.mouse.position = (
                int(round(start_x + (x - start_x) * t)),
                int(round(start_y + (y - start_y) * t)),
            )
            time.sleep(duration_ms / 1000 / steps)

    def click(
        self,
        x: int | None,
        y: int | None,
        button: str = "left",
        clicks: int = 1,
        interval_ms: int = 100,
    ) -> None:
        from pynput.mouse import Button

        name = (button or "left").lower()
        if name not in _BUTTONS:
            raise ValueError(f"unknown mouse button: {button}")
        if x is not None and y is not None:
            self.mouse.position = (int(x), int(y))
        btn = {
            "left": Button.left,
            "right": Button.right,
            "middle": Button.middle,
        }[name]
        for i in range(max(1, clicks)):
            self.mouse.click(btn)
            if i + 1 < clicks and interval_ms:
                time.sleep(interval_ms / 1000)

    def drag(
        self,
        x1: int,
        y1: int,
        x2: int,
        y2: int,
        button: str = "left",
        duration_ms: int = 300,
    ) -> None:
        from pynput.mouse import Button

        name = (button or "left").lower()
        if name not in _BUTTONS:
            raise ValueError(f"unknown mouse button: {button}")
        btn = {
            "left": Button.left,
            "right": Button.right,
            "middle": Button.middle,
        }[name]
        self.mouse.position = (int(x1), int(y1))
        time.sleep(0.05)
        self.mouse.press(btn)
        try:
            self.move(x2, y2, duration_ms=duration_ms)
        finally:
            self.mouse.release(btn)

    def scroll(
        self, dx: int, dy: int, x: int | None = None, y: int | None = None
    ) -> None:
        if x is not None and y is not None:
            self.mouse.position = (int(x), int(y))
        # pynput: positive dy scrolls up/away from the user.
        self.mouse.scroll(int(dx), int(dy))

    # -- keyboard ---------------------------------------------------------
    def type(self, text: str, interval_ms: int = 0) -> None:
        if interval_ms <= 0:
            self.keyboard.type(text)
            return
        delay = interval_ms / 1000
        for char in text:
            self.keyboard.type(char)
            time.sleep(delay)

    def _resolve(self, name: str):
        key = self.key
        lowered = name.lower()
        if lowered in _SPECIAL:
            return getattr(key, _SPECIAL[lowered])
        if lowered.startswith("f") and lowered[1:].isdigit():
            number = int(lowered[1:])
            if 1 <= number <= 24 and hasattr(key, f"f{number}"):
                return getattr(key, f"f{number}")
        if len(name) == 1:
            return name
        raise ValueError(f"unknown key: {name}")

    def press(self, combo: str) -> None:
        parts = [part.strip() for part in combo.split("+") if part.strip()]
        if not parts:
            raise ValueError("empty key combo")
        *modifiers, main = parts

        resolved_modifiers = []
        for modifier in modifiers:
            mapped = _MODIFIERS.get(modifier.lower())
            if mapped is None:
                raise ValueError(f"unknown modifier: {modifier}")
            resolved_modifiers.append(getattr(self.key, mapped))

        main_key = self._resolve(main)
        sequence = [*resolved_modifiers, main_key]

        for key in sequence:
            self.keyboard.press(key)
        for key in reversed(sequence):
            self.keyboard.release(key)
