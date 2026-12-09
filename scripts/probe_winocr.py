"""Probe Windows' native OCR engine (WinRT) for language coverage."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from winsdk.windows.graphics.imaging import (
    BitmapPixelFormat,
    SoftwareBitmap,
)
from winsdk.windows.media.ocr import OcrEngine
from winsdk.windows.storage.streams import DataWriter


def to_software_bitmap(path: Path) -> SoftwareBitmap:
    image = Image.open(path).convert("RGBA")
    width, height = image.size
    rgba = np.asarray(image, dtype=np.uint8)
    bgra = rgba[:, :, [2, 1, 0, 3]].tobytes()

    writer = DataWriter()
    writer.write_bytes(bgra)
    buffer = writer.detach_buffer()
    return SoftwareBitmap.create_copy_from_buffer(
        buffer, BitmapPixelFormat.BGRA8, width, height
    )


async def main() -> int:
    print("max image dimension:", OcrEngine.max_image_dimension)
    languages = OcrEngine.available_recognizer_languages
    print("available languages:", [lang.language_tag for lang in languages])

    engine = OcrEngine.try_create_from_user_profile_languages()
    print("engine from user profile:", engine)
    if engine is None:
        from winsdk.windows.globalization import Language

        for tag in ("tr-TR", "en-US"):
            engine = OcrEngine.try_create_from_language(Language(tag))
            if engine is not None:
                print("fallback engine:", tag)
                break
    if engine is None:
        print("no OCR engine available")
        return 2

    path = Path(sys.argv[1] if len(sys.argv) > 1 else "snapshots/smoke.png")
    bitmap = to_software_bitmap(path)
    result = await engine.recognize_async(bitmap)

    print(f"lines: {len(result.lines)}")
    for line in result.lines[:15]:
        words = line.words
        rect = words[0].bounding_rect if words else None
        where = f"@({int(rect.x)},{int(rect.y)})" if rect else ""
        print(f"  {where:14s} {line.text}")
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    raise SystemExit(asyncio.run(main()))
