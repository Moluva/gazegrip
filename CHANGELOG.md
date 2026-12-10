# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## 0.5.0 - 2026-12-10

### Added

- `ask_user(question, options)`: asks the human through MCP elicitation and
  returns the chosen option (and its index). Clients without elicitation get
  `kind="unsupported"` plus the same options, so the agent can ask in its own
  chat UI.
- `on_ambiguous="ask"` on `click_text`, `click_image`, `ui_click` and
  `ui_set_value`: a tie becomes a question with one option per candidate, and
  the chosen one is clicked (or filled) in the same call.
- `expect_text` + `timeout_s` on `click_text`, `click_image` and `ui_click`:
  the call waits for the result and reports `verified`, so no follow-up
  screenshot is needed.
- `screenshot(include_image=false)`: write proof to disk for a human without
  sending the image to the model (zero image tokens).
- `ocr(compact=true, max_blocks=N)`: returns `text@x,y` lines instead of full
  blocks, for cheaper reads.
- Agent instructions now carry a perception budget: read text before pixels,
  crop and cap screenshots, verify inside the action, never sleep.
- `docs/SPEED.md`: measured costs, the token arithmetic and a checklist.

### Changed

- A refused ambiguous action returns `kind="needs_choice"` with a ready
  `question` and `options`, so asking needs no extra search.
- `ui_set_value` accepts `index` to act on a chosen candidate.

## 0.4.0 - 2026-12-10

### Added

- `pick_text`: lists every visual row that matches a label, with `bounds`,
  `center` and `ambiguous`. `context=` keeps only rows that also contain a word
  (the same line), which tells two identically named menu entries apart.
- `wait_until_stable`: returns once the screen or a region stops animating, so a
  menu is read after it is drawn instead of after a guessed delay.
- `ui_find` now returns every matching element with role, bounds and
  `match_score`, plus `ambiguous`.
- Short-lived vision cache (`GAZEGRIP_CACHE_MS`, default 1000 ms): a locate →
  click → verify step reuses one capture and one OCR pass. Any input action
  invalidates it, and replies carry `cached`.
- `wait_for_text` / `wait_for_image` only re-run OCR/template matching when the
  pixels changed, and report `ocr_runs` / `match_runs`.
- `docs/AGENT_PLAYBOOK.md` and `examples/discord_tatsu_rank.json`.

### Changed

- **`click_text`, `click_image`, `ui_click` and `ui_set_value` now refuse
  ambiguous targets by default** (`require_unique=true`) and return the
  candidates. Pass `require_unique=false` to restore the old first-match
  behavior, or `index=N` to choose deliberately.
- `find_text` and `find_image` return `rows`/`ambiguous` (text) and every match
  (image) instead of a single best hit.
- `wait_for_text` default interval is 0.2 s (OCR is diff-gated, so it is cheap).
- Scenario runner: new `ui_find`, `wait_until_stable` and `pick_text` actions;
  `click_text`, `click_image`, `ui_click` and `ui_set_value` accept `context`,
  `index` and `require_unique`.

### Fixed

- `match_template` rejects a solid-colour template instead of returning
  meaningless matches everywhere.
- Clicking an explicit `index` works even when `require_unique=true`.

## 0.3.0 - 2026-12-09

### Added

- `wait_for_text`, `wait_for_change`, `wait_for_window`, `wait_for_image`:
  deterministic polling instead of fixed sleeps, with `kind="timeout"` replies.
- Windows OCR backend (`Windows.Media.Ocr`) preferred on Windows. Reads every
  installed language pack with full Unicode (Turkish, Cyrillic, Arabic, CJK).
  RapidOCR remains the cross-platform fallback and can be forced with
  `GAZEGRIP_OCR_ENGINE=rapidocr`.
- Annotated screenshots: `screenshot(mark="ocr"|"ui"|"auto", save="...")` draws
  numbered boxes and writes the image to disk for human verification.
- Scenario runner: `gazegrip run scenario.json` executes a JSON step list,
  asserts text/windows/images and prints a PASS/FAIL report (`--json` for CI).
- `ocr`, `find_text` and `click_text` accept `scale`, `enhance` and `engine`.
- `capabilities` reports the active OCR engine and available languages.
- Unit test suite and GitHub Actions CI matrix (Windows/macOS/Linux).
- Brand new documentation: English README, Turkish README, examples, changelog.

### Changed

- Renamed the project from `pcskill` to **gazegrip**. Package, CLI, environment
  variables (`GAZEGRIP_*`) and the audit directory (`~/.gazegrip`) were renamed.
- Platform backends are imported lazily, so importing the library no longer
  touches a display server (makes headless tests and CI possible).

### Fixed

- Python 3.10 installs pin `onnxruntime<1.24`, the last line that still ships
  cp310 wheels (CI caught this on all three platforms).
- Windows installs skip `winsdk` on Python 3.13, where no wheel exists yet;
  OCR falls back to RapidOCR instead of failing at install time.
- `window_focus` now gets past the Windows foreground lock by using
  `AttachThreadInput` plus a synthetic ALT tap.
- Public `find_text`/`find_image` no longer write one audit entry per polling
  iteration; waits log exactly once.

## 0.2.0 - 2026-12-09

### Added

- MCP server over stdio and streamable HTTP, with 26 tools.
- Screen capture (multi-monitor, regions, smart downscaling), mouse, keyboard,
  clipboard, window list/focus.
- Windows UI Automation tree: `ui_tree`, `ui_find`, `ui_click`, `ui_set_value`.
- OCR (`ocr`, `find_text`, `click_text`) and template matching
  (`find_image`, `click_image`).
- Live MJPEG preview: `gazegrip watch` and `serve --preview`.
- Permission scopes, desktop Allow/Deny approval dialog and JSONL audit log.
