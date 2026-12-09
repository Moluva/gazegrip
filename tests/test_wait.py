"""Unit tests for the pixel-diff helper behind wait_for_change."""

from __future__ import annotations

import numpy as np
import pytest

from gazegrip.core.ops_wait import _diff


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
