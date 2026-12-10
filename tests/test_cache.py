"""The short-lived vision cache: reuse within a step, drop on input."""

from __future__ import annotations

import time

import numpy as np

from gazegrip.core import ops, ops_vision, vision_cache
from gazegrip.platforms.base import Capture
from gazegrip.vision import TextBlock


def test_roundtrip_and_invalidate() -> None:
    vision_cache.invalidate()
    key = ("blocks", 1)
    assert vision_cache.get_blocks(key) is None

    blocks = [TextBlock(text="hello", score=1.0, left=1, top=2, width=30, height=10)]
    vision_cache.set_blocks(key, blocks, "fake")
    assert vision_cache.get_blocks(key) == (blocks, "fake")

    vision_cache.invalidate()
    assert vision_cache.get_blocks(key) is None


def test_cache_can_be_disabled(monkeypatch) -> None:
    monkeypatch.setenv("GAZEGRIP_CACHE_MS", "0")
    vision_cache.invalidate()
    vision_cache.set_blocks(("off",), [], "fake")
    assert vision_cache.get_blocks(("off",)) is None


def test_entries_expire(monkeypatch) -> None:
    monkeypatch.setenv("GAZEGRIP_CACHE_MS", "10")
    vision_cache.invalidate()
    vision_cache.set_blocks(("ttl",), [], "fake")
    time.sleep(0.03)
    assert vision_cache.get_blocks(("ttl",)) is None


class _Security:
    def require(self, **_kwargs) -> None:
        return None


class _Screen:
    def __init__(self, image: np.ndarray) -> None:
        self.image = image

    def capture(self, *, monitor=0, region=None, max_width=None, mime="image/png"):
        from gazegrip.vision import encode_image

        data, _ = encode_image(self.image)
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


class _Pointer:
    def __init__(self) -> None:
        self.clicks: list[tuple[int, int]] = []

    def click(self, x, y, button="left", clicks=1, interval_ms=120) -> None:
        self.clicks.append((x, y))


class _Context:
    def __init__(self) -> None:
        self.security = _Security()
        self.screen = _Screen(np.zeros((50, 80, 3), np.uint8))
        self.pointer = _Pointer()


def test_second_read_reuses_the_ocr_pass(monkeypatch) -> None:
    calls = {"n": 0}

    def fake_recognize(*_args, **_kwargs):
        calls["n"] += 1
        return [
            TextBlock(
                text="Saved",
                score=1.0,
                left=10,
                top=10,
                width=40,
                height=12,
            )
        ], "fake"

    monkeypatch.setattr(ops_vision, "recognize", fake_recognize)
    vision_cache.invalidate()
    ctx = _Context()

    first = ops_vision.find_text_raw(ctx, "Saved")
    second = ops_vision.find_text_raw(ctx, "Saved")

    assert calls["n"] == 1
    assert first["found"] is True
    assert first["cached"] is False
    assert second["cached"] is True

    vision_cache.invalidate()
    third = ops_vision.find_text_raw(ctx, "Saved")
    assert calls["n"] == 2
    assert third["cached"] is False


def test_input_action_drops_the_cache(monkeypatch) -> None:
    vision_cache.invalidate()
    vision_cache.set_blocks(("stale",), [], "fake")
    ctx = _Context()

    real_invalidate = vision_cache.invalidate
    calls = {"n": 0}

    def spy() -> None:
        calls["n"] += 1
        real_invalidate()

    monkeypatch.setattr(vision_cache, "invalidate", spy)
    ops.mouse_click(ctx, 5, 5)

    assert calls["n"] == 1
    assert vision_cache.get_blocks(("stale",)) is None
    assert ctx.pointer.clicks == [(5, 5)]
