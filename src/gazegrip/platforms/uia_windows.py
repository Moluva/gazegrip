"""Windows UI Automation backend (via the ``uiautomation`` package)."""

from __future__ import annotations

import difflib
import threading
from typing import Any

from .accessibility import Element

# Roles we surface to the agent. Containers stay traversal-only unless they
# carry a useful name, which keeps the tree small enough for an LLM.
_KEEP_ROLES = {
    "Button",
    "Hyperlink",
    "Edit",
    "CheckBox",
    "RadioButton",
    "ComboBox",
    "ListItem",
    "MenuItem",
    "TabItem",
    "Slider",
    "Spinner",
    "SplitButton",
    "TreeItem",
    "DataItem",
    "Image",
    "Document",
    "TitleBar",
    "ToolBar",
    "Tab",
    "Menu",
    "List",
    "Group",
    "Window",
}

_TEXT_ROLES = {"Text", "Document"}


def _ensure_com() -> None:
    try:
        import uiautomation as auto

        auto.InitializeUIAutomationInCurrentThread()
    except Exception:
        pass


class WindowsAccessibility:
    available = True

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._controls: dict[int, Any] = {}
        self._last_window: str | None = None

    # ------------------------------------------------------------------ utils
    @staticmethod
    def _auto():
        import uiautomation as auto

        return auto

    def _root_control(self, window: str | None):
        auto = self._auto()
        _ensure_com()

        if window:
            from .windows import WindowsWindowManager

            match = next(
                (
                    w
                    for w in WindowsWindowManager().list()
                    if window.casefold() in w.title.casefold()
                    or window.casefold() in w.process.casefold()
                ),
                None,
            )
            if match is None:
                raise LookupError(f"no window matches '{window}'")
            self._last_window = match.title
            return auto.ControlFromHandle(match.handle)

        # No explicit window: use the window that currently has focus.
        try:
            handle = auto.GetForegroundControl().GetTopLevelControl().NativeWindowHandle
        except Exception:
            handle = 0
        if not handle:
            raise RuntimeError("could not determine the foreground window")
        self._last_window = ""
        return auto.ControlFromHandle(handle)

    def _walk(
        self,
        control,
        depth: int,
        budget: list[int],
        out: list[Element],
        include_text: bool,
    ) -> None:
        if depth <= 0 or budget[0] <= 0:
            return
        try:
            children = control.GetChildren()
        except Exception:
            return

        for child in children:
            if budget[0] <= 0:
                return
            try:
                if child.IsOffscreen:
                    continue
                role = (child.ControlTypeName or "").replace("Control", "")
                name = (child.Name or "").strip()
                rect = child.BoundingRectangle
                left, top = int(rect.left), int(rect.top)
                width, height = int(rect.right - rect.left), int(rect.bottom - rect.top)
            except Exception:
                continue

            if width <= 0 or height <= 0:
                continue

            keep = bool(name) and role in _KEEP_ROLES
            if not keep and include_text and role in _TEXT_ROLES and name:
                keep = True

            if keep:
                value = None
                if role in {"Edit", "ComboBox", "Document"}:
                    try:
                        value = child.GetValuePattern().Value
                    except Exception:
                        value = None
                index = len(out)
                budget[0] -= 1
                out.append(
                    Element(
                        index=index,
                        name=name,
                        role=role,
                        left=left,
                        top=top,
                        width=width,
                        height=height,
                        enabled=bool(child.IsEnabled),
                        value=(value or None),
                        depth=depth,
                    )
                )
                with self._lock:
                    self._controls[index] = child

            self._walk(child, depth - 1, budget, out, include_text)

    # ------------------------------------------------------------------- API
    def snapshot(
        self,
        *,
        window: str | None = None,
        depth: int = 4,
        max_nodes: int = 150,
        include_text: bool = False,
    ) -> list[Element]:
        root = self._root_control(window)
        elements: list[Element] = []
        with self._lock:
            self._controls.clear()
        self._walk(root, min(max(depth, 1), 8), [max_nodes], elements, include_text)
        return elements

    def find_all(
        self,
        *,
        query: str,
        role: str | None = None,
        window: str | None = None,
        depth: int = 5,
        max_nodes: int = 400,
        min_score: float = 0.6,
    ) -> list[tuple[float, Element]]:
        """Every element whose name matches, best first.

        Duplicates are real: a button and its text child often share a name,
        and two toolbars can both have a "Close". Nested duplicates at the same
        place are collapsed so they do not look like an ambiguity; genuinely
        separate controls are kept, and the caller decides.
        """
        elements = self.snapshot(
            window=window, depth=depth, max_nodes=max_nodes, include_text=False
        )
        needle = query.strip().casefold()
        if not needle:
            return []

        scored: list[tuple[float, Element]] = []
        for element in elements:
            if role and role.casefold() not in element.role.casefold():
                continue
            if not element.name:
                continue
            name = element.name.casefold()
            if name == needle:
                score = 1.0
            elif needle in name:
                score = 0.9
            elif name in needle:
                score = 0.8
            else:
                score = difflib.SequenceMatcher(None, needle, name).ratio() * 0.75
            if score >= min_score:
                scored.append((round(score, 4), element))

        scored.sort(key=lambda item: (item[0], -item[1].depth), reverse=True)
        unique: list[tuple[float, Element]] = []
        for score, element in scored:
            cx, cy = element.center
            duplicate = any(
                other.role == element.role
                and abs(other.center[0] - cx) <= 4
                and abs(other.center[1] - cy) <= 4
                for _score, other in unique
            )
            if not duplicate:
                unique.append((score, element))
        return unique

    def find(
        self,
        *,
        query: str,
        role: str | None = None,
        window: str | None = None,
        depth: int = 5,
        max_nodes: int = 400,
    ) -> Element | None:
        matches = self.find_all(
            query=query,
            role=role,
            window=window,
            depth=depth,
            max_nodes=max_nodes,
        )
        return matches[0][1] if matches else None

    def invoke(self, element: Element) -> bool:
        with self._lock:
            control = self._controls.get(element.index)
        if control is None:
            return False
        try:
            pattern = control.GetInvokePattern()
            if pattern is not None:
                pattern.Invoke()
                return True
        except Exception:
            pass
        try:
            control.Click(simulateMove=False)
            return True
        except Exception:
            return False

    def set_value(self, element: Element, text: str) -> bool:
        with self._lock:
            control = self._controls.get(element.index)
        if control is None:
            return False
        try:
            control.GetValuePattern().SetValue(text)
            return True
        except Exception:
            return False
