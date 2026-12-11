# README image mocks

The screenshots in `docs/images/` are rendered from these HTML files. Each mock
marks a target with `data-ocr="label"`; an inline script writes the exact
`getBoundingClientRect()` of every marked element into `#ocr-rects`. After
rendering, `annotate_mock.py` feeds those rectangles to the same `annotate()`
function the MCP server uses, so the boxes sit on the element instead of being
drawn by eye.

## Render

From the repository root, with Chrome installed:

```powershell
powershell -ExecutionPolicy Bypass -File tools/mock/render.ps1
```

The script writes `docs/images/game-lobby.png`, `docs/images/ambiguous-join.png`
and `docs/images/github-repo.png`. Chrome is driven headless at 1280x760 with a
1x device scale.

## Files

| File | Purpose |
| --- | --- |
| `game-lobby.html` | Game lobby with five marked targets |
| `ambiguous-join.html` | Two identically named Join buttons and a choice prompt |
| `github-repo.html` | Repository page with nine marked regions |
| `mock.css` | Shared window, tag and colour styles |
| `annotate_mock.py` | Draw gazegrip boxes from the measured DOM rectangles |
| `dump_rects.py` | Print measured rectangles for layout debugging |

These files are documentation tooling. They are not part of the Python package.
