"""Reuse one capture and one OCR pass inside a single agent step.

A locate -> click -> verify sequence is three tool calls on the same picture.
OCR is the slow part (hundreds of milliseconds, sometimes seconds), so running
it three times makes an agent feel slow without making it any more accurate.

This cache keeps the last capture and the last OCR result for a very short
time (``GAZEGRIP_CACHE_MS``, default 1000 ms, ``0`` disables it) and drops both
the moment an input action could have changed the screen. Two rules keep it
honest:

* **Waits bypass it.** ``wait_for_*`` exists to observe change, so it always
  captures fresh frames.
* **Replies say so.** Results carry ``cached: true`` when they were reused, so
  a caller that needs a guaranteed fresh read can ask again.

It is deliberately small: one entry per key, wall-clock TTL, explicit
invalidation. A stale read costs more than a slow one.
"""

from __future__ import annotations

import os
import threading
import time

DEFAULT_TTL_MS = 1000

_lock = threading.Lock()
_generation = 0
_captures: dict[tuple, tuple[int, float, object]] = {}
_blocks: dict[tuple, tuple[int, float, object, str]] = {}


def _ttl_s() -> float:
    raw = os.environ.get("GAZEGRIP_CACHE_MS", str(DEFAULT_TTL_MS))
    try:
        return max(0.0, int(raw) / 1000.0)
    except ValueError:
        return DEFAULT_TTL_MS / 1000.0


def invalidate() -> None:
    """Drop everything. Call after any action that may change the screen."""
    global _generation
    with _lock:
        _generation += 1
        _captures.clear()
        _blocks.clear()


def get_capture(key: tuple) -> object | None:
    ttl = _ttl_s()
    if ttl <= 0:
        return None
    with _lock:
        entry = _captures.get(key)
        if entry is None or entry[0] != _generation:
            return None
        if time.monotonic() - entry[1] > ttl:
            _captures.pop(key, None)
            return None
        return entry[2]


def set_capture(key: tuple, capture: object) -> None:
    if _ttl_s() <= 0:
        return
    with _lock:
        _captures[key] = (_generation, time.monotonic(), capture)


def get_blocks(key: tuple) -> tuple[list, str] | None:
    ttl = _ttl_s()
    if ttl <= 0:
        return None
    with _lock:
        entry = _blocks.get(key)
        if entry is None or entry[0] != _generation:
            return None
        if time.monotonic() - entry[1] > ttl:
            _blocks.pop(key, None)
            return None
        return entry[2], entry[3]


def set_blocks(key: tuple, blocks: list, engine: str) -> None:
    if _ttl_s() <= 0:
        return
    with _lock:
        _blocks[key] = (_generation, time.monotonic(), blocks, engine)


def describe() -> dict:
    """What the cache is doing, for ``capabilities``."""
    with _lock:
        return {
            "ttl_ms": int(_ttl_s() * 1000),
            "captures": len(_captures),
            "ocr_results": len(_blocks),
            "generation": _generation,
        }
