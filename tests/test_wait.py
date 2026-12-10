"""Unit tests for the pixel-diff helper behind wait_for_change."""

from __future__ import annotations

import numpy as np
import pytest

from gazegrip.core import ops_vision, ops_wait
from gazegrip.core.ops_wait import _diff
from gazegrip.platforms.base import Capture
from gazegrip.vision import TextBlock


class _Security:
    def require(self, **_kwargs) -> None:
        return None


class _Context:
    security = _Security()


def _frame(value: int = 0, size: int = 50) -> np.ndarray:
    return np.full((size, size, 3), value, dtype=np.uint8)


def test_identical_frames_do_not_change() -> None:
    frame = _frame(30)
    ratio, bbox = _diff(frame, frame)
    assert ratio == 0.0
    assert bbox is None


def test_single_patch_is_detected_with_bounds() -> None:
    before = _frame()
    after = before.copy()
    after[10:20, 10:20] = 255

    ratio, bbox = _diff(before, after)
    assert ratio == pytest.approx(0.04)  # 100 of 2500 pixels
    assert bbox == [10, 10, 10, 10]


def test_shape_mismatch_counts_as_full_change() -> None:
    ratio, bbox = _diff(_frame(size=20), _frame(size=30))
    assert ratio == 1.0
    assert bbox is None


def test_wait_for_text_does_not_re_ocr_an_unchanged_screen(monkeypatch) -> None:
    from gazegrip.vision import encode_image

    frame = np.zeros((40, 60, 3), np.uint8)
    data, _ = encode_image(frame)
    capture = Capture(
        data=data, mime="image/png", width=60, height=40, left=0, top=0, scale=1.0
    )
    monkeypatch.setattr(
        ops_vision, "capture_frame", lambda *_args, **_kwargs: (capture, False)
    )

    calls = {"n": 0}

    def fake_recognize(*_args, **_kwargs):
        calls["n"] += 1
        return [
            TextBlock(text="Idle", score=1.0, left=1, top=1, width=20, height=10)
        ], "fake"

    monkeypatch.setattr(ops_wait, "recognize", fake_recognize)

    result = ops_wait.wait_for_text(_Context(), "Saved", timeout_s=0.3, interval_s=0.1)

    assert result["timed_out"] is True
    assert result["ocr_runs"] == 1
    assert result["attempts"] >= 2
    assert calls["n"] == 1
