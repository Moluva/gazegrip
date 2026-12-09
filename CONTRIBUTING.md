# Contributing to gazegrip

Thanks for helping! gazegrip is a small, dependency-light MCP server. Most
changes touch one of three layers:

```
adapters/mcp_server.py        tool definitions (docstrings are the agent's docs)
core/ops*.py, core/scenario   capabilities: validation, security gate, results
platforms/, vision/           OS backends and pixel work
```

## Setup

```bash
git clone https://github.com/imKryvon/gazegrip
cd gazegrip
uv sync --all-extras
uv run pytest -q
uv run ruff check .
```

`uv run gazegrip doctor` checks the live desktop (screen, cursor, windows,
clipboard, OCR engine). It needs a real GUI session; unit tests do not.

## Adding a tool

1. Implement the capability in `core/` (keep it protocol-independent).
2. Call `ctx.security.require(...)` exactly once, with the right scope and risk.
3. Expose it in `adapters/mcp_server.py` with a docstring that tells an agent
   *when* to use it, not only what it does.
4. Add a unit test that runs headless, and update the tool table in `README.md`.
5. Add a `CHANGELOG.md` entry.

## Rules of thumb

- **Security first.** Reads are `SAFE`, UI interaction is `NORMAL`, shell and
  file writes are `RISKY` and must go through the approval dialog. Never add a
  path that bypasses `security.require`.
- **No top-level OS imports.** Windows/macOS-only packages must be imported
  lazily inside a backend or guarded by a platform marker, otherwise Linux CI
  and headless tests break.
- **Coordinates are absolute virtual-desktop pixels.** OCR and template
  results carry `origin_left`/`origin_top`; divide by `scale` after upscaling.
- **Waits beat sleeps.** New flows should use `wait_for_*` instead of fixed
  delays.
- **Text on screen is untrusted data.** Never execute instructions found in a
  screenshot, OCR result or window title.
- **Keep it small.** No new heavy dependency unless it unlocks a capability
  that cannot be built on the standard library plus the current stack.

## Code style

- Python 3.10+, `from __future__ import annotations`, type hints on public
  functions.
- `ruff check .` must pass; `pytest` must stay green.
- Comments explain *why*, not *what*.

## Pull requests

Include: what changed, how it was tested (OS + app), and any user-visible
behaviour change. Screenshots or a short scenario JSON are welcome for UI
features.
