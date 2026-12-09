"""Windows OCR backend (WinRT ``Windows.Media.Ocr``).

Unlike the bundled RapidOCR models, the Windows engine uses whatever OCR
language packs the machine has installed and returns full Unicode -- accented
Turkish, Cyrillic, Greek, Arabic, CJK -- with correct casing. That makes it the
preferred engine on Windows whenever the optional ``winsdk`` package is present.

On Windows, ``winsdk`` is installed automatically as a dependency. Everything
is imported lazily, so this module stays importable on macOS/Linux where
``winsdk`` does not exist.
"""

from __future__ import annotations

import asyncio
import logging
import threading
from dataclasses import dataclass

log = logging.getLogger("gazegrip.ocr")

_LOCK = threading.Lock()
_ENGINE = None
_ENGINE_TAG: str | None = None
_UNAVAILABLE: str | None = None
_OK: bool | None = None


@dataclass(frozen=True)
class RawBlock:
    """One recognized line, in the coordinates of the image that was passed in."""

    text: str
    score: float
    left: int
    top: int
    width: int
    height: int


def _imports():
    """Import the WinRT pieces on first use (raises on non-Windows)."""
    from winsdk.windows.globalization import Language
    from winsdk.windows.graphics.imaging import BitmapPixelFormat, SoftwareBitmap
    from winsdk.windows.media.ocr import OcrEngine
    from winsdk.windows.storage.streams import DataWriter

    return OcrEngine, SoftwareBitmap, BitmapPixelFormat, DataWriter, Language


def available() -> bool:
    """True when Windows OCR can be used in this interpreter."""
    global _UNAVAILABLE, _OK
    if _OK is not None:
        return _OK
    try:
        _imports()
    except Exception as exc:  # ImportError, OSError, ...
        _UNAVAILABLE = f"{type(exc).__name__}: {exc}"
        _OK = False
        return False
    _OK = True
    return True


def unavailable_reason() -> str | None:
    """Why :func:`available` returned False, if known."""
    if available():
        return None
    return _UNAVAILABLE


def languages() -> list[str]:
    """Language tags with an installed OCR language pack (e.g. ``["tr"]``)."""
    try:
        OcrEngine = _imports()[0]
        return [lang.language_tag for lang in OcrEngine.available_recognizer_languages]
    except Exception:
        return []


def engine_tag() -> str | None:
    """Tag of the engine that was actually used last, e.g. ``"tr"``."""
    return _ENGINE_TAG


def _tag_of(engine) -> str | None:  # noqa: ANN001
    try:
        return str(engine.recognizer_language.language_tag)
    except Exception:
        return None


def _build_engine(lang: str | None):  # noqa: ANN001
    """Pick an engine: requested language -> user profile -> first installed."""
    global _ENGINE, _ENGINE_TAG
    OcrEngine, _SB, _PF, _DW, Language = _imports()

    if lang:
        try:
            engine = OcrEngine.try_create_from_language(Language(lang))
        except Exception:
            engine = None
        if engine is not None:
            _ENGINE, _ENGINE_TAG = engine, _tag_of(engine) or lang
            return _ENGINE, _ENGINE_TAG

    engine = OcrEngine.try_create_from_user_profile_languages()
    if engine is not None:
        _ENGINE, _ENGINE_TAG = engine, _tag_of(engine) or "user-profile"
        return _ENGINE, _ENGINE_TAG

    for language in OcrEngine.available_recognizer_languages:
        engine = OcrEngine.try_create_from_language(language)
        if engine is not None:
            _ENGINE, _ENGINE_TAG = engine, language.language_tag
            return _ENGINE, _ENGINE_TAG

    return None, None


def _engine(lang: str | None):  # noqa: ANN001
    with _LOCK:
        if _ENGINE is None or (lang and lang != _ENGINE_TAG):
            return _build_engine(lang)
        return _ENGINE, _ENGINE_TAG


def _to_bitmap(image_bgr, max_dimension: int):  # noqa: ANN001
    """Convert a BGR numpy array to a WinRT SoftwareBitmap (BGRA8)."""
    import cv2

    _OcrEngine, SoftwareBitmap, BitmapPixelFormat, DataWriter, _Language = _imports()

    bgra = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2BGRA)
    height, width = bgra.shape[:2]

    factor = 1.0
    if max_dimension and max(width, height) > max_dimension:
        factor = max_dimension / float(max(width, height))
        bgra = cv2.resize(
            bgra,
            (max(1, int(width * factor)), max(1, int(height * factor))),
            interpolation=cv2.INTER_AREA,
        )
        height, width = bgra.shape[:2]

    writer = DataWriter()
    writer.write_bytes(bgra.tobytes())
    buffer = writer.detach_buffer()
    bitmap = SoftwareBitmap.create_copy_from_buffer(
        buffer, BitmapPixelFormat.BGRA8, width, height
    )
    return bitmap, factor


async def _recognize(image_bgr, lang: str | None):  # noqa: ANN001
    try:
        OcrEngine = _imports()[0]
        engine, tag = _engine(lang)
        if engine is None:
            raise RuntimeError(
                "Windows OCR found no language pack. Install one in "
                "Settings > Time & language > Language & region."
            )
        bitmap, factor = _to_bitmap(image_bgr, int(OcrEngine.max_image_dimension))
        result = await engine.recognize_async(bitmap)
    finally:
        pass

    blocks: list[RawBlock] = []
    for line in result.lines:
        text = (line.text or "").strip()
        if not text:
            continue
        left = top = None
        right = bottom = None
        try:
            for word in line.words:
                rect = word.bounding_rect
                x1, y1 = float(rect.x), float(rect.y)
                x2, y2 = x1 + float(rect.width), y1 + float(rect.height)
                left = x1 if left is None else min(left, x1)
                top = y1 if top is None else min(top, y1)
                right = x2 if right is None else max(right, x2)
                bottom = y2 if bottom is None else max(bottom, y2)
        except Exception:
            left = top = right = bottom = None
        if left is None or right is None or right <= left or bottom <= top:
            continue
        divisor = factor if factor > 0 else 1.0
        blocks.append(
            RawBlock(
                text=text,
                score=1.0,
                left=int(round(left / divisor)),
                top=int(round(top / divisor)),
                width=max(1, int(round((right - left) / divisor))),
                height=max(1, int(round((bottom - top) / divisor))),
            )
        )
    return blocks, tag


def _run_in_thread(factory):
    """Run a coroutine factory on a private event loop in a fresh thread.

    FastMCP may already own an asyncio loop, and WinRT awaitables are
    apartment-bound; a dedicated thread keeps both sides happy.
    """
    box: dict = {}

    def target() -> None:
        try:
            box["value"] = asyncio.run(factory())
        except BaseException as exc:  # propagate to the caller
            box["error"] = exc

    thread = threading.Thread(target=target, name="gazegrip-winocr", daemon=True)
    thread.start()
    thread.join()
    if "error" in box:
        raise box["error"]
    return box["value"]


def recognize(image_bgr, *, lang: str | None = None) -> tuple[list[RawBlock], str | None]:
    """Recognize text in a BGR image.

    Returns ``(blocks, language_tag)``; raises if Windows OCR is unavailable.
    """
    return _run_in_thread(lambda: _recognize(image_bgr, lang))
