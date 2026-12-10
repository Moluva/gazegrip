"""Accessibility-tree abstraction.

Pixels are a last resort: when an OS exposes the UI tree we can target elements
by name/role instead of guessing coordinates, which is far more reliable.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Element:
    index: int
    name: str
    role: str
    left: int
    top: int
    width: int
    height: int
    enabled: bool = True
    value: str | None = None
    depth: int = 0

    @property
    def center(self) -> tuple[int, int]:
        return self.left + self.width // 2, self.top + self.height // 2

    def as_dict(self) -> dict:
        cx, cy = self.center
        return {
            "index": self.index,
            "role": self.role,
            "name": self.name,
            "center": [cx, cy],
            "bounds": [self.left, self.top, self.width, self.height],
            "enabled": self.enabled,
            "value": self.value,
        }


class Accessibility(Protocol):
    available: bool

    def snapshot(
        self,
        *,
        window: str | None = None,
        depth: int = 4,
        max_nodes: int = 150,
        include_text: bool = False,
    ) -> list[Element]: ...

    def find(
        self,
        *,
        query: str,
        role: str | None = None,
        window: str | None = None,
        depth: int = 5,
        max_nodes: int = 400,
    ) -> Element | None: ...

    def find_all(
        self,
        *,
        query: str,
        role: str | None = None,
        window: str | None = None,
        depth: int = 5,
        max_nodes: int = 400,
        min_score: float = 0.6,
    ) -> list[tuple[float, Element]]: ...

    def invoke(self, element: Element) -> bool: ...

    def set_value(self, element: Element, text: str) -> bool: ...


class UnavailableAccessibility:
    """Used on platforms without an implemented backend."""

    available = False

    def _fail(self):  # noqa: ANN001
        raise RuntimeError(
            "The accessibility tree is not implemented on this platform yet "
            "(Windows only for now). Use screenshot + mouse_click instead."
        )

    def snapshot(self, **_kwargs) -> list[Element]:
        self._fail()

    def find(self, **_kwargs) -> Element | None:
        self._fail()

    def find_all(self, **_kwargs) -> list[tuple[float, Element]]:
        self._fail()

    def invoke(self, _element: Element) -> bool:
        self._fail()

    def set_value(self, _element: Element, _text: str) -> bool:
        self._fail()
