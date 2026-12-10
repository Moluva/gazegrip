"""Locator behaviour: never guess when several targets match.

These tests use a fake screen/pointer/accessibility backend so they exercise
the decision logic (refuse vs. click, context vs. index) without a real desktop
and without running OCR.
"""

from __future__ import annotations

import numpy as np
import pytest

from gazegrip.core import ops_vision, vision_cache
from gazegrip.core.ops_ui import ui_click
from gazegrip.core.ops_vision import click_image, click_text, find_text_raw
from gazegrip.platforms.accessibility import Element
from gazegrip.platforms.base import Capture
from gazegrip.vision import TextBlock, encode_image


class FakeSecurity:
    def require(self, **_kwargs) -> None:
        return None


class FakePointer:
    def __init__(self) -> None:
        self.clicks: list[tuple[int, int]] = []

    def click(self, x, y, button="left", clicks=1, interval_ms=120) -> None:
        self.clicks.append((x, y))


class FakeScreen:
    def __init__(self, image: np.ndarray) -> None:
        self.image = image

    def capture(self, *, monitor=0, region=None, max_width=None, mime="image/png"):
        data, _scale = encode_image(self.image)
        height, width = self.image.shape[:2]
        return Capture(
            data=data,
            mime="image/png",
            width=width,
            height=height,
            left=0,
            top=0,
            scale=1.0,
        )


class FakeAccessibility:
    available = True

    def __init__(self, candidates: list[tuple[float, Element]]) -> None:
        self.candidates = candidates
        self.invoked: list[Element] = []

    def find_all(self, **_kwargs):
        return self.candidates

    def invoke(self, element: Element) -> bool:
        self.invoked.append(element)
        return True


class FakeContext:
    def __init__(
        self,
        *,
        blocks: list[TextBlock] | None = None,
        image: np.ndarray | None = None,
        accessibility: FakeAccessibility | None = None,
    ) -> None:
        self.security = FakeSecurity()
        self.pointer = FakePointer()
        self.blocks = blocks or []
        self.screen = FakeScreen(
            image if image is not None else np.zeros((200, 300, 3), np.uint8)
        )
        self.accessibility = accessibility


@pytest.fixture(autouse=True)
def _clean_cache():
    vision_cache.invalidate()
    yield
    vision_cache.invalidate()


def _menu() -> list[TextBlock]:
    return [
        TextBlock(text="/rank", score=1.0, left=100, top=100, width=50, height=16),
        TextBlock(text="Rank Card", score=1.0, left=160, top=101, width=90, height=14),
        TextBlock(text="Tatsu", score=1.0, left=500, top=102, width=45, height=14),
        TextBlock(text="/rank", score=1.0, left=100, top=130, width=50, height=16),
        TextBlock(text="OtherBot", score=1.0, left=500, top=131, width=60, height=14),
    ]


def _patch_ocr(monkeypatch: pytest.MonkeyPatch, blocks: list[TextBlock]) -> None:
    def fake_read(ctx, monitor, region, *, scale, grayscale, enhance, engine, fresh=False):
        return blocks, "fake", False

    monkeypatch.setattr(ops_vision, "_read", fake_read)


def test_click_text_refuses_duplicate_rows_by_default(monkeypatch) -> None:
    _patch_ocr(monkeypatch, _menu())
    ctx = FakeContext(blocks=_menu())

    result = click_text(ctx, "/rank")

    assert result["clicked"] is False
    assert result["ambiguous"] is True
    assert len(result["candidates"]) == 2
    assert ctx.pointer.clicks == []


def test_click_text_context_selects_the_right_row(monkeypatch) -> None:
    _patch_ocr(monkeypatch, _menu())
    ctx = FakeContext(blocks=_menu())

    result = click_text(ctx, "/rank", context="Tatsu")

    assert result["clicked"] is True
    assert "Tatsu" in result["row_text"]
    assert result["ambiguous"] is False
    assert len(ctx.pointer.clicks) == 1
    x, _y = ctx.pointer.clicks[0]
    assert 100 <= x <= 150  # the "/rank" label, not the bot name at x=500


def test_click_text_index_is_a_deliberate_choice(monkeypatch) -> None:
    _patch_ocr(monkeypatch, _menu())
    ctx = FakeContext(blocks=_menu())

    result = click_text(ctx, "/rank", index=1)

    assert result["clicked"] is True
    assert "OtherBot" in result["row_text"]
    assert len(ctx.pointer.clicks) == 1


def test_find_text_reports_rows_and_ambiguity(monkeypatch) -> None:
    _patch_ocr(monkeypatch, _menu())

    result = find_text_raw(FakeContext(), "/rank")

    assert result["found"] is True
    assert result["ambiguous"] is True
    assert len(result["rows"]) == 2

    narrowed = find_text_raw(FakeContext(), "/rank", context="Tatsu")
    assert narrowed["ambiguous"] is False
    assert len(narrowed["rows"]) == 1


def _icon_patch() -> np.ndarray:
    """A textured 10x10 icon; a solid-colour crop is ambiguous by nature."""
    base = np.random.default_rng(7).integers(0, 256, (10, 10), dtype=np.uint8)
    return np.dstack([base, base, base])


def _repeated_icon() -> np.ndarray:
    image = np.zeros((200, 300, 3), np.uint8)
    patch = _icon_patch()
    image[20:30, 20:30] = patch
    image[20:30, 150:160] = patch
    return image


def test_click_image_refuses_a_repeated_icon(tmp_path, monkeypatch) -> None:
    template = tmp_path / "icon.png"
    template.write_bytes(encode_image(_icon_patch())[0])
    ctx = FakeContext(image=_repeated_icon())

    result = click_image(ctx, str(template))

    assert result["clicked"] is False
    assert result["ambiguous"] is True
    assert len(result["candidates"]) == 2
    assert ctx.pointer.clicks == []


def test_click_image_index_picks_one_match(tmp_path) -> None:
    template = tmp_path / "icon.png"
    template.write_bytes(encode_image(_icon_patch())[0])
    ctx = FakeContext(image=_repeated_icon())

    result = click_image(ctx, str(template), index=1)

    assert result["clicked"] is True
    assert result["at"] == result["candidates"][1]["center"]
    assert len(ctx.pointer.clicks) == 1


def _element(index: int, name: str, role: str, left: int, enabled: bool = True) -> Element:
    return Element(
        index=index,
        name=name,
        role=role,
        left=left,
        top=10,
        width=80,
        height=24,
        enabled=enabled,
    )


def test_ui_click_refuses_two_distinct_controls() -> None:
    accessibility = FakeAccessibility(
        [
            (1.0, _element(1, "Save", "Button", 10)),
            (0.9, _element(2, "Save", "MenuItem", 200)),
        ]
    )
    ctx = FakeContext(accessibility=accessibility)

    result = ui_click(ctx, query="Save")

    assert result["clicked"] is False
    assert result["ambiguous"] is True
    assert len(result["candidates"]) == 2
    assert accessibility.invoked == []


def test_ui_click_index_chooses_a_candidate() -> None:
    accessibility = FakeAccessibility(
        [
            (1.0, _element(1, "Save", "Button", 10)),
            (0.9, _element(2, "Save", "MenuItem", 200)),
        ]
    )

    result = ui_click(FakeContext(accessibility=accessibility), query="Save", index=1)

    assert result["clicked"] is True
    assert [element.index for element in accessibility.invoked] == [2]


def test_ui_click_ignores_a_disabled_duplicate() -> None:
    accessibility = FakeAccessibility(
        [
            (1.0, _element(1, "Save", "Button", 10, enabled=False)),
            (1.0, _element(2, "Save", "Button", 10, enabled=True)),
        ]
    )

    result = ui_click(FakeContext(accessibility=accessibility), query="Save")

    assert result["clicked"] is True
    assert result["ambiguous"] is False
    assert [element.index for element in accessibility.invoked] == [2]


def test_click_text_ask_returns_a_question_instead_of_clicking(monkeypatch) -> None:
    _patch_ocr(monkeypatch, _menu())
    ctx = FakeContext(blocks=_menu())

    result = click_text(ctx, "/rank", on_ambiguous="ask")

    assert result["kind"] == "needs_choice"
    assert result["clicked"] is False
    assert len(result["options"]) == 2
    assert result["options"][0].startswith("/rank")
    assert "Which one" in result["question"]
    assert ctx.pointer.clicks == []


def test_click_image_ask_returns_one_option_per_match(tmp_path) -> None:
    template = tmp_path / "icon.png"
    template.write_bytes(encode_image(_icon_patch())[0])
    ctx = FakeContext(image=_repeated_icon())

    result = click_image(ctx, str(template), on_ambiguous="ask")

    assert result["kind"] == "needs_choice"
    assert result["clicked"] is False
    assert len(result["options"]) == 2
    assert ctx.pointer.clicks == []


def test_ui_click_ask_names_the_role_and_position() -> None:
    accessibility = FakeAccessibility(
        [
            (1.0, _element(1, "Save", "Button", 10)),
            (0.9, _element(2, "Save", "MenuItem", 200)),
        ]
    )

    result = ui_click(FakeContext(accessibility=accessibility), query="Save", on_ambiguous="ask")

    assert result["kind"] == "needs_choice"
    assert result["clicked"] is False
    assert result["options"][0].startswith("Button: Save")
    assert result["options"][1].startswith("MenuItem: Save")
    assert accessibility.invoked == []


def test_click_text_expect_text_reports_verified(monkeypatch) -> None:
    _patch_ocr(monkeypatch, _menu())
    ctx = FakeContext(blocks=_menu())
    seen = {}

    def fake_wait(ctx_, text, **kwargs):
        seen["text"] = text
        return {"satisfied": True, "elapsed_s": 0.2, "attempts": 2, "ocr_runs": 1}

    monkeypatch.setattr("gazegrip.core.ops_wait.wait_for_text", fake_wait)

    result = click_text(ctx, "/rank", context="Tatsu", expect_text="Rank Card")

    assert result["clicked"] is True
    assert result["verified"] is True
    assert result["verification"]["expect_text"] == "Rank Card"
    assert seen["text"] == "Rank Card"


def test_click_text_expect_text_failure_is_not_reported_as_success(monkeypatch) -> None:
    _patch_ocr(monkeypatch, _menu())
    ctx = FakeContext(blocks=_menu())

    monkeypatch.setattr(
        "gazegrip.core.ops_wait.wait_for_text",
        lambda *_args, **_kwargs: {"satisfied": False, "elapsed_s": 10.0},
    )

    result = click_text(ctx, "/rank", context="Tatsu", expect_text="Rank Card")

    assert result["clicked"] is True
    assert result["verified"] is False
    assert "did not appear" in result["hint"]
