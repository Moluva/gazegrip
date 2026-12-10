"""Text recognition (Windows OCR / RapidOCR) and template matching (OpenCV).

Two OCR engines are supported:

``winrt``
    The OCR engine built into Windows (``Windows.Media.Ocr``). Reads every
    installed language pack and returns full Unicode. Preferred on Windows.
``rapidocr``
    The bundled PP-OCR ONNX models. Works everywhere, but ships with a
    Chinese+English dictionary, so non-ASCII accents may be lost.

Pick one with ``GAZEGRIP_OCR_ENGINE=auto|winrt|rapidocr`` (default ``auto``)
and a language with ``GAZEGRIP_OCR_LANG`` (e.g. ``tr``, ``de``, ``ja``).
"""

from __future__ import annotations

import logging
import os
import threading
from dataclasses import dataclass

import numpy as np

from . import winrt_ocr

log = logging.getLogger("gazegrip.ocr")

ENGINES = ("auto", "winrt", "rapidocr")

_lock = threading.Lock()
_engine = None


def _engine_instance():
    """Lazily build the RapidOCR engine, honouring optional custom models.

    Environment overrides (for a Turkish/Latin model, for example):
      GAZEGRIP_OCR_REC_MODEL  path to a PP-OCR rec .onnx model
      GAZEGRIP_OCR_KEYS       path to the matching character dictionary
      GAZEGRIP_OCR_DET_MODEL  path to a custom detection model
    """
    global _engine
    with _lock:
        if _engine is None:
            from rapidocr_onnxruntime import RapidOCR

            kwargs = {}
            if os.environ.get("GAZEGRIP_OCR_REC_MODEL"):
                kwargs["rec_model_path"] = os.environ["GAZEGRIP_OCR_REC_MODEL"]
            if os.environ.get("GAZEGRIP_OCR_KEYS"):
                kwargs["rec_keys_path"] = os.environ["GAZEGRIP_OCR_KEYS"]
            if os.environ.get("GAZEGRIP_OCR_DET_MODEL"):
                kwargs["det_model_path"] = os.environ["GAZEGRIP_OCR_DET_MODEL"]
            _engine = RapidOCR(**kwargs) if kwargs else RapidOCR()
        return _engine


def resolve_engine(engine: str | None = None) -> str:
    """Resolve ``auto`` to the best available engine for this machine."""
    wanted = (engine or os.environ.get("GAZEGRIP_OCR_ENGINE") or "auto").strip().lower()
    if wanted not in ENGINES:
        raise ValueError(
            f"Unknown OCR engine '{wanted}'. Choose one of: {', '.join(ENGINES)}."
        )
    if wanted == "auto":
        return "winrt" if winrt_ocr.available() else "rapidocr"
    return wanted


def engine_report(engine: str | None = None) -> dict:
    """Describe OCR availability, for ``capabilities`` and ``doctor``."""
    resolved = resolve_engine(engine)
    return {
        "engine": resolved,
        "requested": engine or os.environ.get("GAZEGRIP_OCR_ENGINE") or "auto",
        "languages": winrt_ocr.languages(),
        "winrt_available": winrt_ocr.available(),
        "winrt_reason": winrt_ocr.unavailable_reason(),
    }


def decode_image(data: bytes):
    """Decode PNG/JPEG bytes into a BGR numpy array."""
    import cv2

    buffer = np.frombuffer(data, np.uint8)
    image = cv2.imdecode(buffer, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("could not decode the image")
    return image


def encode_image(
    image_bgr,
    *,
    mime: str = "image/png",
    max_width: int | None = None,
) -> tuple[bytes, float]:
    """Encode a BGR array as PNG/JPEG, optionally downscaling the wider edge.

    Returns ``(data, scale)`` where ``scale`` is captured/source pixels, the
    same convention as :class:`~gazegrip.platforms.base.Capture`.
    """
    import cv2

    image = image_bgr
    if image is None or image.size == 0 or image.shape[0] == 0 or image.shape[1] == 0:
        raise ValueError("cannot encode an empty image")
    scale = 1.0
    if max_width and image.shape[1] > max_width:
        scale = max_width / float(image.shape[1])
        width = int(max_width)
        height = max(1, int(round(image.shape[0] * scale)))
        image = cv2.resize(image, (width, height), interpolation=cv2.INTER_AREA)

    jpeg = "jpeg" in mime.lower() or "jpg" in mime.lower()
    extension = ".jpg" if jpeg else ".png"
    params = (
        [int(cv2.IMWRITE_JPEG_QUALITY), 85]
        if jpeg
        else [int(cv2.IMWRITE_PNG_COMPRESSION), 6]
    )
    ok, buffer = cv2.imencode(extension, image, params)
    if not ok:
        raise ValueError("could not encode the image")
    return buffer.tobytes(), scale


def prepare_image(
    image_bgr,
    *,
    scale: float = 1.0,
    grayscale: bool = False,
    enhance: bool = False,
):
    """Upscale / preprocess before recognition.

    Upscaling helps a lot with small UI text (menus, cards, badges) which the
    detector would otherwise merge or drop.
    """
    import cv2

    image = image_bgr
    if scale and abs(scale - 1.0) > 1e-3:
        image = cv2.resize(
            image, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC
        )
    if grayscale or enhance:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        if enhance:
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
            gray = clahe.apply(gray)
        image = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    return image


@dataclass(frozen=True)
class TextBlock:
    text: str
    score: float
    left: int
    top: int
    width: int
    height: int
    origin_left: int = 0
    origin_top: int = 0

    @property
    def center(self) -> tuple[int, int]:
        return (
            self.origin_left + self.left + self.width // 2,
            self.origin_top + self.top + self.height // 2,
        )

    def as_dict(self) -> dict:
        cx, cy = self.center
        return {
            "text": self.text,
            "score": round(self.score, 3),
            "center": [cx, cy],
            "bounds": [
                self.origin_left + self.left,
                self.origin_top + self.top,
                self.width,
                self.height,
            ],
        }


def _rapidocr_blocks(
    prepared,
    origin: tuple[int, int],
    divisor: float,
) -> list[TextBlock]:
    engine = _engine_instance()
    try:
        result, _elapsed = engine(prepared)
    except TypeError:
        result, _elapsed = engine(prepared, use_det=True, use_cls=True, use_rec=True)

    blocks: list[TextBlock] = []
    for item in result or []:
        try:
            box, text, score = item[0], item[1], float(item[2])
        except Exception:
            continue
        text = (text or "").strip()
        if not text:
            continue
        xs = [float(point[0]) / divisor for point in box]
        ys = [float(point[1]) / divisor for point in box]
        left, top = int(min(xs)), int(min(ys))
        width, height = int(max(xs) - left), int(max(ys) - top)
        if width <= 0 or height <= 0:
            continue
        blocks.append(
            TextBlock(
                text=text,
                score=score,
                left=left,
                top=top,
                width=width,
                height=height,
                origin_left=origin[0],
                origin_top=origin[1],
            )
        )
    return blocks


def _winrt_blocks(
    prepared,
    origin: tuple[int, int],
    divisor: float,
    lang: str | None,
) -> tuple[list[TextBlock], str]:
    raw, tag = winrt_ocr.recognize(prepared, lang=lang)
    blocks = [
        TextBlock(
            text=item.text,
            score=item.score,
            left=int(round(item.left / divisor)),
            top=int(round(item.top / divisor)),
            width=max(1, int(round(item.width / divisor))),
            height=max(1, int(round(item.height / divisor))),
            origin_left=origin[0],
            origin_top=origin[1],
        )
        for item in raw
    ]
    return blocks, f"winrt:{tag}" if tag else "winrt"


def recognize(
    image_bgr,
    origin: tuple[int, int] = (0, 0),
    *,
    scale: float = 1.0,
    grayscale: bool = False,
    enhance: bool = False,
    engine: str | None = None,
    lang: str | None = None,
) -> tuple[list[TextBlock], str]:
    """Run OCR and return ``(absolute-coordinate blocks, engine name)``.

    ``scale`` upscales the image before recognition; geometry is divided back
    down so coordinates always match the original pixels.
    """
    prepared = prepare_image(
        image_bgr, scale=scale, grayscale=grayscale, enhance=enhance
    )
    divisor = scale if scale and scale > 0 else 1.0
    wanted = resolve_engine(engine)

    if wanted == "winrt":
        try:
            blocks, used = _winrt_blocks(
                prepared,
                origin,
                divisor,
                lang or os.environ.get("GAZEGRIP_OCR_LANG"),
            )
            return blocks, used
        except Exception as exc:
            log.warning("Windows OCR failed (%s); falling back to RapidOCR", exc)

    return _rapidocr_blocks(prepared, origin, divisor), "rapidocr"


def ocr_blocks(
    image_bgr,
    origin: tuple[int, int] = (0, 0),
    *,
    scale: float = 1.0,
    grayscale: bool = False,
    enhance: bool = False,
    engine: str | None = None,
    lang: str | None = None,
) -> list[TextBlock]:
    """Backwards-compatible wrapper around :func:`recognize`."""
    blocks, _engine = recognize(
        image_bgr,
        origin,
        scale=scale,
        grayscale=grayscale,
        enhance=enhance,
        engine=engine,
        lang=lang,
    )
    return blocks


@dataclass(frozen=True)
class ImageMatch:
    score: float
    left: int
    top: int
    width: int
    height: int
    origin_left: int = 0
    origin_top: int = 0

    @property
    def center(self) -> tuple[int, int]:
        return (
            self.origin_left + self.left + self.width // 2,
            self.origin_top + self.top + self.height // 2,
        )

    def as_dict(self) -> dict:
        cx, cy = self.center
        return {
            "score": round(self.score, 4),
            "center": [cx, cy],
            "bounds": [
                self.origin_left + self.left,
                self.origin_top + self.top,
                self.width,
                self.height,
            ],
        }


def match_template(
    screen_bgr,
    template_bgr,
    *,
    threshold: float = 0.8,
    max_results: int = 5,
    origin: tuple[int, int] = (0, 0),
) -> list[ImageMatch]:
    """Find a template inside a screenshot (grayscale, normalized correlation)."""
    import cv2

    screen_gray = cv2.cvtColor(screen_bgr, cv2.COLOR_BGR2GRAY)
    template_gray = cv2.cvtColor(template_bgr, cv2.COLOR_BGR2GRAY)

    if float(template_gray.std()) < 1e-3:
        raise ValueError(
            "template has no contrast (solid colour); crop an area with visible detail"
        )

    if (
        template_gray.shape[0] > screen_gray.shape[0]
        or template_gray.shape[1] > screen_gray.shape[1]
    ):
        raise ValueError("template is larger than the captured screen area")

    result = cv2.matchTemplate(screen_gray, template_gray, cv2.TM_CCOEFF_NORMED)
    height, width = template_gray.shape[:2]

    matches: list[ImageMatch] = []
    working = result.copy()
    for _ in range(max(1, max_results)):
        _min_val, max_val, _min_loc, max_loc = cv2.minMaxLoc(working)
        if max_val < threshold:
            break
        x, y = int(max_loc[0]), int(max_loc[1])
        matches.append(
            ImageMatch(
                score=float(max_val),
                left=x,
                top=y,
                width=width,
                height=height,
                origin_left=origin[0],
                origin_top=origin[1],
            )
        )
        x0 = max(0, x - width // 2)
        y0 = max(0, y - height // 2)
        working[y0 : y + height // 2 + 1, x0 : x + width // 2 + 1] = -1.0

    return matches
