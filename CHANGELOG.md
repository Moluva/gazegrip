# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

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
