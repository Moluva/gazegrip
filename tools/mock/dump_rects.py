from __future__ import annotations

import json
import re

for name in ("github-repo", "game-lobby", "ambiguous-join"):
    html = open(f"tools/mock/{name}-dom.html", encoding="utf-8").read()
    match = re.search(r'<pre id="ocr-rects"[^>]*>(.*?)</pre>', html, re.S)
    assert match, name
    raw = (
        match.group(1)
        .replace("&quot;", '"')
        .replace("&amp;", "&")
        .replace("&lt;", "<")
        .replace("&gt;", ">")
    )
    print("==", name)
    for item in json.loads(raw):
        x, y = item["x"], item["y"]
        w, h = item["w"], item["h"]
        print(f"  {item['label']!r:42s} x={x:7.1f} y={y:7.1f} w={w:7.1f} h={h:7.1f} bottom={y + h:7.1f}")
