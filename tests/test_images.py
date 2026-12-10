"""Unit tests for screenshot annotation and image helpers (no screen required)."""

from __future__ import annotations

import numpy as np
import pytest

from gazegrip.vision import TextBlock, decode_image, encode_image
from gazegrip.vision.annotate import annotate


def _blank(height: int = 200, width: int = 300) -> np.ndarray:
    return np.zeros((height, width, 3), dtype=np.uint8)


def test_annotate_draws_without_mutating_the_source() -> None:
    image = _blank()
    block = TextBlock(text="hello", score=1.0, left=10, top=20, width=80, height=20)

    output = annotate(image, blocks=[block])

    assert output.shape == image.shape
    assert (output != image).any()
    assert not image.any()


def test_annotate_honours_capture_origin() -> None:
    image = _blank()
    block = TextBlock(
        text="shifted",
        score=1.0,
        left=10,
        top=10,
        width=50,
        height=20,
        origin_left=500,
        origin_top=300,
    )
    # Absolute bounds are 510,310 in screen space; inside a capture at 500,300
    # the box belongs at 10,10.
    output = annotate(image, origin=(500, 300), blocks=[block])
    assert output[0:40, 0:70].any()
    assert not output[100:150, 100:200].any()


def test_annotate_accepts_plain_objects() -> None:
    class Element:
        left, top, width, height = 5, 5, 40, 20
        name = "OK"

    output = annotate(_blank(), elements=[Element()])
    assert output[0:30, 0:50].any()


def test_encode_decode_roundtrip() -> None:
    image = _blank(50, 80)
    image[:, :] = (10, 20, 30)

    data, scale = encode_image(image)
    assert scale == 1.0

    decoded = decode_image(data)
    assert decoded.shape == image.shape
    assert decoded[0, 0].tolist() == [10, 20, 30]


def test_encode_downscales_wide_images() -> None:
    data, scale = encode_image(_blank(100, 400), max_width=200)
    assert scale == 0.5
    assert decode_image(data).shape[1] == 200


def test_encode_rejects_empty_image() -> None:
    with pytest.raises(ValueError):
        encode_image(np.zeros((0, 0, 3), dtype=np.uint8))


def test_decode_rejects_garbage() -> None:
    with pytest.raises(ValueError):
        decode_image(b"not an image")


def test_match_template_rejects_a_solid_colour_template() -> None:
    from gazegrip.vision import match_template

    with pytest.raises(ValueError, match="contrast"):
        match_template(
            np.zeros((50, 50, 3), np.uint8),
            np.full((10, 10, 3), 255, np.uint8),
        )
