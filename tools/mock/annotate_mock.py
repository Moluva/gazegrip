"""Draw gazegrip-style annotation boxes from measured DOM rectangles.

The mock HTML marks each target with data-ocr="label"; a small script writes
the exact getBoundingClientRect() of every target into #ocr-rects. This tool
reads that JSON and calls the same annotate() used by the MCP server, so the
boxes sit exactly on the rendered text.
"""

from __future__ import annotations

import json
import re
import sys

sys.path.insert(0, "src")

import cv2  # noqa: E402

from gazegrip.vision import TextBlock  # noqa: E402
from gazegrip.vision.annotate import annotate  # noqa: E402


def _rects(dom_path: str) -> list[dict]:
    html = open(dom_path, encoding="utf-8").read()
    match = re.search(r'<pre id="ocr-rects"[^>]*>(.*?)</pre>', html, re.S)
    if not match:
        raise SystemExit("no #ocr-rects in the DOM dump")
    raw = (
        match.group(1)
        .replace("&quot;", '"')
        .replace("&#x27;", "'")
        .replace("&amp;", "&")
        .replace("&lt;", "<")
        .replace("&gt;", ">")
    )
    return json.loads(raw)


def main() -> None:
    png, dom, out, caption = sys.argv[1:5]
    image = cv2.imread(png)
    if image is None:
        raise SystemExit(f"cannot read {png}")

    blocks = []
    for item in _rects(dom):
        pad = 3
        blocks.append(
            TextBlock(
                text=item["label"],
                score=1.0,
                left=max(0, round(item["x"]) - pad),
                top=max(0, round(item["y"]) - pad),
                width=max(1, round(item["w"]) + pad * 2),
                height=max(1, round(item["h"]) + pad * 2),
            )
        )

    canvas = annotate(image, blocks=blocks, caption=None if caption == "auto" else caption)
    cv2.imwrite(out, canvas)
    print(f"{len(blocks)} boxes -> {out}")


if __name__ == "__main__":
    main()
