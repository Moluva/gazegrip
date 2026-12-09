"""End-to-end check for the v0.2 features: UIA, OCR, template matching, watch.

Screen-content independent: it OCRs whatever is on screen, then searches for a
string it just read, so it never depends on a particular window being open.

Usage:  uv run python scripts/feature_selftest.py
"""

from __future__ import annotations

import difflib
import json
import sys
import time
import urllib.request
from pathlib import Path

import cv2
import numpy as np

from gazegrip.config import load_config
from gazegrip.core import ops_ui, ops_vision
from gazegrip.core.context import build_context
from gazegrip.watch import WatchServer

ROOT = Path(__file__).resolve().parent.parent
SNAPSHOTS = ROOT / "snapshots"


def check(label: str, condition: bool, detail: str = "") -> bool:
    print(f"[{'ok' if condition else 'FAIL'}] {label}{(' -> ' + detail) if detail else ''}")
    return condition


def main() -> int:
    ctx = build_context(load_config())
    failures = 0

    # 1. accessibility tree --------------------------------------------------
    try:
        tree = ops_ui.ui_tree(ctx, window="Dosya Gezgini", max_nodes=30)
        count = tree["count"]
        failures += not check("ui_tree (File Explorer)", count > 5, f"{count} elements")
        if count:
            roles = {e["role"] for e in tree["elements"]}
            failures += not check(
                "ui_tree has actionable roles",
                bool(roles & {"Button", "Edit"}),
                str(sorted(roles)[:6]),
            )
    except Exception as exc:
        failures += not check("ui_tree", False, f"{type(exc).__name__}: {exc}")

    found = ops_ui.ui_find(ctx, "geri", window="Dosya Gezgini")
    failures += not check(
        "ui_find('geri')",
        bool(found.get("found")),
        found.get("element", {}).get("name", "not found"),
    )

    # 2. OCR + fuzzy text search --------------------------------------------
    blocks = ops_vision.ocr(ctx, min_score=0.6)
    failures += not check("ocr", blocks["count"] > 5, f"{blocks['count']} text blocks")

    longest = max(blocks["blocks"], key=lambda b: len(b["text"])) if blocks["count"] else None
    if longest and len(longest["text"]) >= 8:
        target = longest["text"][:24]
        result = ops_vision.find_text(ctx, target, min_score=0.6)
        best = result["matches"][0] if result["count"] else None
        failures += not check(
            "find_text (read-then-search)",
            bool(best) and best["match_score"] >= 0.9,
            f"{target!r} -> {best['text']!r} ({best['match_score']})" if best else "not found",
        )
    else:
        failures += not check("find_text (read-then-search)", False, "no usable OCR text")

    # Turkish diacritics are dropped by the default OCR model; the matcher must
    # still recognize the word.
    failures += not check(
        "normalize Turkish diacritics",
        ops_vision.normalize("Bağlılık") == "baglilik",
        ops_vision.normalize("Bağlılık"),
    )
    score = difflib.SequenceMatcher(
        None, ops_vision.normalize("bağlılık"), ops_vision.normalize("baglllik")
    ).ratio()
    failures += not check("fuzzy match survives OCR noise", score > 0.85, f"ratio={score:.2f}")

    # 3. template matching ---------------------------------------------------
    SNAPSHOTS.mkdir(exist_ok=True)
    grab = ctx.screen.capture(monitor=0, max_width=0, mime="image/png")
    screen = cv2.imdecode(np.frombuffer(grab.data, np.uint8), cv2.IMREAD_COLOR)

    # Crop a stable strip (the browser tab bar) and search for it again.
    crop_x, crop_y, crop_w, crop_h = 420, 8, 240, 34
    template = screen[crop_y : crop_y + crop_h, crop_x : crop_x + crop_w]
    template_path = SNAPSHOTS / "template.png"
    cv2.imwrite(str(template_path), template)

    matches = ops_vision.find_image(ctx, str(template_path), threshold=0.85)
    best = matches["matches"][0] if matches["count"] else None
    expected_x = crop_x + crop_w // 2
    failures += not check(
        "find_image (self-crop)",
        bool(best) and abs(best["center"][0] - expected_x) <= 4,
        f"center={best['center']} expected_x={expected_x}" if best else "not found",
    )

    # 4. live preview server -------------------------------------------------
    try:
        server = WatchServer(ctx, port=0, fps=4, max_width=800).start()
        time.sleep(0.3)
        with urllib.request.urlopen(f"{server.url}state", timeout=5) as response:
            state = json.loads(response.read())
        failures += not check("watch /state", "cursor" in state, str(state))

        with urllib.request.urlopen(f"{server.url}snapshot.jpg", timeout=10) as response:
            frame = response.read()
        failures += not check(
            "watch /snapshot.jpg",
            frame[:2] == b"\xff\xd8" and len(frame) > 1000,
            f"{len(frame)} bytes",
        )
        server.stop()
    except Exception as exc:
        failures += not check("watch server", False, f"{type(exc).__name__}: {exc}")

    print(f"\n{failures} failure(s)")
    return failures


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    raise SystemExit(main())
