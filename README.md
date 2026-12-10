# gazegrip

**Eyes and hands for AI agents.**

[![PyPI](https://img.shields.io/pypi/v/gazegrip.svg)](https://pypi.org/project/gazegrip/)
[![Python](https://img.shields.io/pypi/pyversions/gazegrip.svg)](https://pypi.org/project/gazegrip/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![MCP](https://img.shields.io/badge/protocol-MCP-6f42c1.svg)](https://modelcontextprotocol.io)
[![GitHub](https://img.shields.io/badge/GitHub-Moluva%2Fgazegrip-181717?logo=github)](https://github.com/Moluva/gazegrip)

gazegrip is one local [MCP](https://modelcontextprotocol.io) server that lets
**any AI agent see your screen and use your mouse, keyboard and windows** — on
Windows, macOS and Linux.

It works even when the model cannot see images: OCR turns pixels into text, the
accessibility tree exposes named buttons, and template matching finds icons. A
text-only model can still say *"click the Save button, wait for the dialog, read
the result"*.

```
[ AI agent ] ──MCP──> [ gazegrip ] ──> screen · mouse · keyboard · windows · clipboard
                                      OCR · accessibility tree · templates · shell
```

No cloud. No account. The server runs on your machine, behind your permission
scopes and an approval dialog.

![gazegrip annotated screenshot](docs/demo.png)

*Every OCR block gets a number, so a text-only agent or a human can check the
coordinates before a click lands.*

---

## Contents

- [Why gazegrip](#why-gazegrip)
- [Install](#install)
- [Connect your agent](#connect-your-agent)
- [Quick tour](#quick-tour)
- [Tools](#tools)
- [Deterministic waits](#deterministic-waits)
- [Ambiguous targets](#ambiguous-targets)
- [Fast, not slow](#fast-not-slow)
- [Annotated screenshots](#annotated-screenshots)
- [Scenarios](#scenarios)
- [Live preview](#live-preview)
- [Coordinates](#coordinates)
- [Security](#security)
- [Platforms](#platforms)
- [OCR and languages](#ocr-and-languages)
- [Configuration](#configuration)
- [CLI](#cli)
- [Architecture](#architecture)
- [Limits](#limits-honest-list)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)

---

## Why gazegrip

Most computer-use stacks assume a vision model. gazegrip assumes nothing:

| Layer | What it gives the agent | Needs vision? |
| --- | --- | --- |
| Accessibility tree (Windows UIA) | Buttons, fields, menus by **name** and coordinates | no |
| OCR | Every line of text with a **clickable center** | no |
| Template matching | Icons and canvas controls by **image crop** | no |
| Screenshots | Pixels, plain or **annotated with numbered boxes** | optional |

On top of that it is built for reliable automation, not demos:

- **Deterministic waits** — `wait_for_text` / `wait_for_change` / `wait_for_window` / `wait_for_image` / `wait_until_stable` instead of `sleep(4)`.
- **No blind clicks** — text, image and accessibility locators report every candidate and refuse when the target is ambiguous.
- **Ask, don't guess** — an ambiguous click returns a question with one option per candidate; `on_ambiguous="ask"` asks and clicks the answer.
- **Token-aware** — text-first locators, compact OCR, `expect_text` verification in one call, and `include_image=false` proof that costs no image tokens.
- **Short-lived reuse** — one capture/OCR pass serves a locate → click → verify step; input invalidates it.
- **One standard interface** — MCP over stdio or HTTP. Claude Desktop, Cline, Roo, OpenCode, Cursor, your own agent.
- **Approval-gated** — reading is free; shell and destructive actions ask you first and are written to an audit log.
- **Cross-platform** — Win32 + UI Automation, macOS Quartz, Linux X11 (`wmctrl` / `xdotool`).
- **No telemetry** — nothing leaves your machine.

## Install

Requires **Python 3.10+**. [uv](https://docs.astral.sh/uv/) is the easiest path:

```bash
# run without installing
uvx gazegrip serve

# or install a command
pipx install gazegrip
gazegrip doctor
```

> **Before the first PyPI release** you can run straight from the repository:
>
> ```bash
> uvx --from git+https://github.com/Moluva/gazegrip gazegrip serve
> ```

`doctor` prints a JSON report for screens, cursor, windows, clipboard and the
active OCR engine:

```json
{
  "version": "0.5.0",
  "platform": "win32",
  "checks": {
    "screen": { "ok": true, "value": [{ "index": 1, "width": 1920, "height": 1080 }] },
    "ocr": { "ok": true, "value": { "engine": "winrt", "languages": ["tr"] } }
  }
}
```

Prefer pip? `pip install gazegrip` works the same way.

## Connect your agent

The command is always the same: `uvx gazegrip serve` (stdio). Set
`GAZEGRIP_SCOPES` in the environment to choose permissions.

### Claude Desktop

`claude_desktop_config.json` (macOS: `~/Library/Application Support/Claude/`,
Windows: `%APPDATA%\Claude\`):

```json
{
  "mcpServers": {
    "gazegrip": {
      "command": "uvx",
      "args": ["gazegrip", "serve"],
      "env": { "GAZEGRIP_SCOPES": "read,input" }
    }
  }
}
```

> On Windows, if the client cannot find `uvx`, use the full path to `uvx.exe`.

### Cline / Roo (VS Code)

`cline_mcp_settings.json`:

```json
{
  "mcpServers": {
    "gazegrip": {
      "command": "uvx",
      "args": ["gazegrip", "serve"],
      "env": { "GAZEGRIP_SCOPES": "read,input" },
      "disabled": false
    }
  }
}
```

### OpenCode

`~/.config/opencode/opencode.jsonc`:

```jsonc
{
  "mcp": {
    "servers": {
      "gazegrip": {
        "type": "local",
        "command": ["uvx", "gazegrip", "serve"],
        "environment": { "GAZEGRIP_SCOPES": "read,input" }
      }
    }
  }
}
```

### Cursor

`~/.cursor/mcp.json` (or `.cursor/mcp.json` in a project) uses the same
`mcpServers` shape as Claude Desktop.

### Any other MCP client

- **stdio:** command `uvx`, args `["gazegrip", "serve"]`.
- **HTTP:** `gazegrip serve --http --port 8000` exposes streamable HTTP (and
  SSE where the transport is unsupported) on `127.0.0.1`.

## Quick tour

A typical agent loop:

```
screen_info()                      # learn the display layout once
screenshot(max_width=1280)         # look
window_focus("Discord")            # bring the app forward
click_text("message")              # OCR finds the box, clicks its center
type_text("/rank")                 # type
wait_until_stable(quiet_s=0.6)     # let the autocomplete finish drawing
pick_text("/rank", context="Tatsu")  # which row belongs to Tatsu?
click_text("/rank", context="Tatsu", require_unique=True)
key_press("enter")                 # send
wait_for_text("rank card")         # return as soon as the bot answers
ocr(region="...")                  # read the answer
screenshot(mark="ocr", save="evidence.png")
```

`context` is matched inside the same visual row, not anywhere on screen. If two
menu entries share a label, `pick_text` returns `ambiguous: true` and the
candidate rows instead of letting the agent guess. See [Ambiguous
labels](#ambiguous-labels).

The agent instructions in the MCP handshake teach this order:

1. `window_focus` + `key_press` — keyboard shortcuts are the most reliable.
2. `ui_tree` / `ui_click` / `ui_set_value` — target elements by name.
3. `find_text` / `click_text` — OCR when there is no accessible name.
4. `find_image` / `click_image` — icons and canvas UIs.
5. `mouse_click` at raw coordinates — last resort.

## Tools

33 tools, all available over MCP. Scopes: `read`, `input`, `system`.

### Perception (read)

| Tool | What it does |
| --- | --- |
| `capabilities` | Enabled scopes, approval mode, OCR engine, platform |
| `screen_info` | Displays, pixel bounds, cursor position |
| `screenshot` | Capture a monitor or region; `mark="ocr"\|"ui"`, `save=path`, `include_image=false` |
| `window_list` | Visible windows: title, process, bounds, focus |
| `cursor_position` | Cursor coordinates |
| `clipboard_read` | Clipboard text |
| `audit_tail` | Recent audit entries |
| `ui_tree` | Accessibility tree with names, roles, coordinates |
| `ui_find` | Elements by fuzzy name; each candidate with role and bounds |
| `ocr` | All text on screen with scores and centers; `compact=true` for "text@x,y" lines |
| `find_text` | Locate text, returns match scores, row text and centers |
| `pick_text` | List the rows that match a label and flag them as ambiguous |
| `find_image` | Locate a template crop; returns every match |
| `wait_for_text` | Block until text appears/disappears; `context=` narrows to one row |
| `wait_for_change` | Block until pixels change |
| `wait_for_window` | Block until a window exists/is visible/is focused |
| `wait_for_image` | Block until a template appears |
| `wait_until_stable` | Block until the screen (or region) stops animating |

### Human in the loop

| Tool | What it does |
| --- | --- |
| `ask_user` | Ask a question with up to 9 options; elicitation when the client supports it, otherwise returns the options to ask in chat |

### Input (input)

| Tool | What it does |
| --- | --- |
| `mouse_move` | Move the cursor |
| `mouse_click` | Click, double-click, any button |
| `mouse_drag` | Press, move, release |
| `mouse_scroll` | Wheel, optionally at a position |
| `type_text` | Type or paste text (Unicode-safe) |
| `key_press` | `enter`, `ctrl+s`, `alt+tab`, … |
| `window_focus` | Bring a window to the foreground |
| `clipboard_write` | Replace clipboard text |
| `ui_click` | Click by element name (UIA invoke when possible); refuses duplicates; `on_ambiguous="ask"`, `expect_text=` |
| `ui_set_value` | Fill a field by its accessible name; refuses duplicates; `on_ambiguous="ask"` |
| `click_text` | OCR find + click; `context=`, `index=`, `require_unique=`, `on_ambiguous="ask"`, `expect_text=` |
| `click_image` | Template find + click; `index=`, `require_unique=`, `on_ambiguous="ask"`, `expect_text=` |

### System

| Tool | What it does |
| --- | --- |
| `shell_exec` | Run a command (scope `system`, always approval) |

`wait` is also available for fixed delays, mainly as a fallback.

## Deterministic waits

Fixed sleeps are the main source of flaky UI automation. These tools poll the
real state and return immediately when it changes:

```json
{ "action": "wait_for_text", "text": "Saved", "timeout_s": 15 }
{ "action": "wait_for_text", "text": "/rank", "context": "Tatsu", "timeout_s": 5 }
{ "action": "wait_until_stable", "region": "0,0,600,400", "quiet_s": 0.6 }
{ "action": "wait_for_change", "region": "0,0,600,200", "threshold": 0.02 }
{ "action": "wait_for_window", "query": "Discord", "state": "focused" }
{ "action": "wait_for_image", "template_path": "icons/ok.png" }
```

On timeout they return `ok: false, kind: "timeout"` with `elapsed_s` and
`attempts`, so the agent can adapt instead of guessing.

`wait_until_stable` is the one to reach for when a panel or menu is still
animating: it returns once the picture has been quiet for `quiet_s` seconds.
Reading a half-drawn list is the usual cause of a missing or merged OCR block.
Waits only re-run OCR when the pixels changed (`ocr_runs` in the reply), so a
short interval costs a capture, not a full recognition pass.

## Ambiguous targets

This is a general rule, not an app-specific workaround: in any interface two
controls can carry the same label. Slash commands from two bots, two "Save"
buttons (a dialog and the page behind it), a toolbar icon repeated in a list,
two fields both labelled "Search". Clicking "the first match" is a coin flip.

Every locator reports the candidates instead of hiding them:

```python
pick_text("/rank")                    # found=True, ambiguous=True, two rows
pick_text("/rank", context="Tatsu")   # one row: the one that also says Tatsu
ui_find("Save")                       # two candidates with roles and bounds
find_image("icons/close.png")         # every place the icon appears
```

Then act deliberately:

```python
click_text("/rank", context="Tatsu")  # context must be on the same visual row
click_image("icons/close.png", index=2)
ui_click("Save", index=0)             # accessibility name + deliberate index
```

- `click_text`, `click_image`, `ui_click` and `ui_set_value` default to
  `require_unique=true`: when several distinct targets match they refuse, return
  `candidates`, and change nothing. `require_unique=false` is the explicit
  opt-out for "any match is fine".
- `context` (text) must appear on the **same visual row**, which is what tells
  one menu entry from an identically named one; `index=N` picks a candidate when
  no distinguishing text exists.
- `find_text` returns `rows`, `find_image` returns each match, and `ui_find`
  returns each element with role and bounds, so a caller can choose by position
  or role before clicking.
- Prefer targets that are unique by construction: a keyboard shortcut, a
  type-to-filter box, or an accessibility name.

When a human is present, ask instead of deciding for them. A refusal carries
`kind="needs_choice"` with a ready question and one option per candidate:

```python
click_text("/rank")                     # refuses, options: both rows
click_text("/rank", on_ambiguous="ask") # asks, then clicks the answer
ask_user("Which account?", ["work", "personal"])
```

`on_ambiguous="ask"` and `ask_user` use MCP elicitation when the client supports
it; otherwise they return the options so the agent can ask in its own chat UI
and retry with `index=N`. With nobody to ask, the refusal *is* the right result.

The full recipe, including keyboard navigation and Electron caveats, is in
[`docs/AGENT_PLAYBOOK.md`](docs/AGENT_PLAYBOOK.md). A runnable scenario lives in
[`examples/discord_tatsu_rank.json`](examples/discord_tatsu_rank.json).

## Fast, not slow

Accuracy and speed pull in opposite directions only when every check re-reads
the whole screen. gazegrip keeps one capture and one OCR pass alive for
`GAZEGRIP_CACHE_MS` (default 1000 ms):

- `pick_text` -> `click_text` -> `find_text` on an unchanged screen reuses the
  same OCR result and returns `cached: true`. Any input action (click, key,
  type, scroll, focus) drops it immediately.
- Waits always capture fresh frames, but skip OCR while the pixels are
  unchanged, so `interval_s=0.2` is affordable.
- A wait returns on the first satisfied poll; there is no minimum sleep.

Set `GAZEGRIP_CACHE_MS=0` to disable reuse and always read a fresh frame.

### Spend perception, not turns

A screenshot is an image the model pays for on every later message; text is
nearly free. Measured on a 1080p desktop: a 1400 px screenshot is about 1,470
tokens, 800 px about 480, a card-sized crop about 230, and the same region as
OCR text about 200.

- Read text first: `find_text`, `pick_text`, `ocr(region=...)`, `ui_find`.
- Take a screenshot for layout, appearance, or proof — not before and after
  every action. Crop with `region=`, cap with `max_width=800..1024`.
- `screenshot(save="proof.png", include_image=false)` writes proof for a human
  without sending the image to the model.
- `ocr(compact=true)` returns `text@x,y` lines instead of full blocks.
- `click_text(..., expect_text="Rank Card")` locates, clicks and verifies in one
  call: fewer turns, and `verified` is the evidence.
- `ask_user` / `on_ambiguous="ask"` turn a tie into one question instead of a
  guess.

The full checklist, including the honest limits of OCR, is in
[`docs/SPEED.md`](docs/SPEED.md).

## Annotated screenshots

Ask for numbered boxes around everything OCR or the UI tree found:

```python
screenshot(mark="ocr", save="evidence.png")
```

Each box carries its index; the same text and coordinates are returned by
`ocr`/`ui_tree`. This lets a human (or a vision model) verify that the agent is
about to click the right thing.

From the CLI:

```bash
gazegrip snapshot evidence.png --mark ocr
gazegrip snapshot ui.png --mark ui --window "Notepad"
```

## Scenarios

A scenario is a JSON file of steps with assertions. Run it once, keep it in the
repo, and re-run it after every change:

```json
{
  "name": "notepad type and verify",
  "defaults": { "timeout_s": 10 },
  "steps": [
    { "action": "wait_for_window", "query": "Notepad", "state": "visible" },
    { "action": "focus", "query": "Notepad" },
    { "action": "type", "text": "hello from gazegrip" },
    { "action": "assert_text", "text": "hello from gazegrip" },
    { "action": "screenshot", "save": "snapshots/notepad.png", "mark": "ocr" }
  ]
}
```

```bash
gazegrip run examples/notepad.json
```

```
notepad type and verify: PASS (5 passed, 0 failed, 0 skipped, 3.14s)
  [PASS]  1. wait_for_window
  [PASS]  2. focus
  [PASS]  3. type
  [PASS]  4. assert_text
  [PASS]  5. screenshot
```

`--json` gives a machine-readable report; `--continue-on-error` keeps going
after a failure. Steps can be marked `"optional": true`. Actions cover focus,
mouse, keyboard, OCR, waits, assertions, screenshots, the UI tree and shell —
see `ACTIONS` in [`src/gazegrip/core/scenario.py`](src/gazegrip/core/scenario.py).

Examples: [`notepad.json`](examples/notepad.json),
[`discord_rank.json`](examples/discord_rank.json).

## Live preview

Watch what the agent sees, with cursor position and the focused window:

```bash
gazegrip watch                  # http://127.0.0.1:8765
gazegrip serve --preview        # MCP server + live preview together
```

The stream is MJPEG (5 fps by default). `/snapshot.jpg` returns one frame,
`/state` returns JSON.

## Coordinates

All coordinates are **absolute virtual-desktop pixels**, origin at the top-left
of the primary display. Negative values are valid on multi-monitor setups.

- `monitor=0` captures every display; `monitor=1..n` captures one.
- A capture may be downscaled for token economy. The response includes `left`,
  `top`, `width`, `height` and `scale`:

```
screen_x = left + image_x / scale
screen_y = top  + image_y / scale
```

- Results from `ui_tree`, `find_text`, `ocr` and `find_image` already carry
  absolute `center`/`bounds`, so no scaling is needed.

## Security

Permission scopes, enabled with `GAZEGRIP_SCOPES` (default `read,input`):

| Scope | Grants |
| --- | --- |
| `read` | screenshots, window list, clipboard read, OCR, UI tree |
| `input` | mouse, keyboard, clipboard write, window focus |
| `system` | shell commands (always approval) |
| `files` | file operations (reserved) |

Approval behaviour with `GAZEGRIP_APPROVAL`:

- `prompt` (default) — risky actions show a desktop Allow/Deny dialog.
- `auto` — run without asking (trusted machines only).
- `deny` — always refuse risky actions.

Every decision is appended to `~/.gazegrip/audit.jsonl`. Typed text and
clipboard contents are redacted by default (`GAZEGRIP_REDACT=0` to disable).
`GAZEGRIP_SHELL_ALLOWLIST` restricts `shell_exec` to command prefixes.

> **Prompt injection:** text on screen is untrusted input. An agent that can
> both read a web page and run shell commands can be tricked into doing so.
> Keep `system` disabled while browsing untrusted content, and read the approval
> dialog. See [SECURITY.md](SECURITY.md).

## Platforms

| Feature | Windows | macOS | Linux (X11) |
| --- | --- | --- | --- |
| Screen capture | ✅ | ✅ | ✅ |
| Mouse / keyboard | ✅ | ✅ | ✅ |
| Window list / focus | ✅ Win32 | ✅ with `pyobjc-framework-Quartz` | ✅ `wmctrl` or `xdotool` |
| Accessibility tree | ✅ UI Automation | — | — |
| OCR | ✅ Windows OCR + RapidOCR | ✅ RapidOCR | ✅ RapidOCR |
| Live preview | ✅ | ✅ | ✅ |

Notes:

- **macOS:** grant *Screen Recording* and *Accessibility* permissions to the
  app that launches gazegrip. Install `pyobjc-framework-Quartz` for window
  enumeration (plain `uvx` does not include it).
- **Linux:** Wayland restricts global input/capture to XWayland; use an X11
  session or the compositor's portal for full coverage.
- **Windows:** a non-elevated agent cannot type into elevated windows (UIPI),
  and the UAC secure desktop is untouchable by design.

## OCR and languages

gazegrip chooses the best engine automatically (`GAZEGRIP_OCR_ENGINE=auto`):

1. **Windows OCR** (`Windows.Media.Ocr`) — reads every **installed language
   pack** with full Unicode: Turkish, Cyrillic, Greek, Arabic, Japanese, Korean,
   Chinese… No model download. Install more languages in
   *Settings → Time & language*.
2. **RapidOCR** (bundled PP-OCR ONNX) — works on macOS/Linux and as a fallback.
   Its dictionary is Chinese+English, so accents may be dropped
   (`bağlılık` → `baglllik`). Matching is accent-insensitive, so searches still
   work.

Check what you have:

```bash
gazegrip doctor | grep -A4 '"ocr"'
```

Tips for small UI text (menus, badges, rank cards):

```
ocr(region="...", scale=2, enhance=True)
```

`scale` upscales before recognition and maps coordinates back; `enhance`
applies CLAHE contrast normalization. You can also point RapidOCR at custom
models with `GAZEGRIP_OCR_REC_MODEL`, `GAZEGRIP_OCR_KEYS` and
`GAZEGRIP_OCR_DET_MODEL`.

## Configuration

Every setting is an environment variable with a safe default.

| Variable | Default | Meaning |
| --- | --- | --- |
| `GAZEGRIP_HOME` | `~/.gazegrip` | Audit log directory |
| `GAZEGRIP_SCOPES` | `read,input` | Enabled permission scopes |
| `GAZEGRIP_APPROVAL` | `prompt` | `prompt`, `auto` or `deny` |
| `GAZEGRIP_APPROVAL_TIMEOUT` | `120` | Dialog timeout, seconds |
| `GAZEGRIP_AUDIT` | `1` | Write the JSONL audit log |
| `GAZEGRIP_REDACT` | `1` | Redact text/clipboard arguments |
| `GAZEGRIP_SHELL_ALLOWLIST` | empty | `;`-separated command prefixes |
| `GAZEGRIP_MAX_CAPTURE_WIDTH` | `1920` | Default downscale limit |
| `GAZEGRIP_MAX_OUTPUT_CHARS` | `20000` | Tool output truncation |
| `GAZEGRIP_OCR_ENGINE` | `auto` | `auto`, `winrt` or `rapidocr` |
| `GAZEGRIP_OCR_LANG` | system | Force a Windows OCR language tag, e.g. `tr` |

## CLI

```bash
gazegrip serve [--http] [--host H] [--port P] [--preview [PORT]]
gazegrip doctor
gazegrip snapshot shot.png [--monitor N] [--region x,y,w,h] [--max-width N]
                          [--mark ocr|ui|auto] [--window QUERY]
gazegrip windows
gazegrip focus "Discord"
gazegrip ui [--window QUERY] [--depth N] [--max-nodes N] [--text]
gazegrip ocr [--monitor N] [--region x,y,w,h] [--min-score F]
             [--scale F] [--enhance] [--engine auto|winrt|rapidocr]
gazegrip run scenario.json [--json] [--continue-on-error]
gazegrip watch [--host H] [--port P] [--fps N] [--max-width N] [--no-browser]
gazegrip audit [-n N]
```

## Architecture

```
src/gazegrip/
├── adapters/mcp_server.py   MCP tools + agent instructions (the only protocol layer)
├── core/
│   ├── ops.py               capture, windows, pointer, keyboard, clipboard, shell
│   ├── ops_ui.py            accessibility actions
│   ├── ops_vision.py        OCR search, template matching, click helpers
│   ├── ops_wait.py          wait_for_* polling primitives
│   ├── scenario.py          JSON scenario runner
│   └── context.py           wires backends together (lazy imports)
├── platforms/
│   ├── base.py              protocol + value types
│   ├── capture_mss.py       fast cross-platform screen capture
│   ├── input_pynput.py      mouse / keyboard
│   ├── windows.py           Win32 windows, DPI, foreground lock
│   ├── uia_windows.py       UI Automation tree
│   ├── macos.py             Quartz + osascript
│   └── linux.py             wmctrl / xdotool
├── vision/
│   ├── __init__.py          engine selection, encode/decode, templates
│   ├── winrt_ocr.py         Windows OCR backend
│   └── annotate.py          numbered overlays
├── cli.py                   serve | doctor | snapshot | run | watch | …
├── watch.py                 MJPEG preview server
├── security.py              scopes + risk gate
├── approval.py              tkinter Allow/Deny dialog
├── audit.py                 JSONL log with redaction
└── config.py                environment-driven settings
```

Design rules:

- The core never imports a protocol; MCP, CLI and scenarios all call the same
  functions.
- OS-specific imports are lazy or platform-gated, so headless CI stays green.
- Every capability goes through `security.require` exactly once.
- Screen text is data, never instructions.

## Limits (honest list)

- **Electron/Chromium apps** (VS Code, Slack, Discord…) often expose empty UIA
  `Pane`s; OCR is the reliable path there.
- **Accessibility trees** are Windows-only for now; macOS AX and Linux AT-SPI
  are on the roadmap.
- **Windows OCR** needs the language pack installed; otherwise RapidOCR's
  Latin coverage is used. The `winsdk` wheel currently stops at Python 3.12;
  on Python 3.13 Windows, gazegrip uses RapidOCR automatically.
- **Elevated windows** cannot be automated from a non-elevated process (UIPI),
  and UAC's secure desktop cannot be controlled.
- **Wayland** limits global capture/input; use X11 or a portal.
- **macOS** needs Screen Recording + Accessibility permissions and `pyobjc` for
  window enumeration.
- This is **not a sandbox**. It is a local automation tool for a user who can
  already control the machine.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `screenshot` is black | macOS Screen Recording permission; Wayland restrictions |
| `window_focus` returns `focused: false` | same integrity level; the foreground lock fix needs the latest version |
| OCR finds nothing | install a Windows language pack, or try `scale=2, enhance=True` |
| OCR drops accents | expected with RapidOCR; install Windows OCR or a Latin model |
| `ui_tree` returns empty panes | Electron app; use `find_text` / `click_text` |
| `shell_exec` denied | enable `system` scope and approve the dialog, or `GAZEGRIP_APPROVAL=auto` |
| MCP client shows no tools | run the exact command manually: `uvx gazegrip serve` |
| Timeouts everywhere | use `wait_for_*` with a realistic `timeout_s` and read `elapsed_s` |

Run `gazegrip doctor` first; it checks screen, cursor, windows, clipboard and
OCR in one shot.

## Contributing

Bug reports and PRs are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md);
security issues go through a private advisory ([SECURITY.md](SECURITY.md)).
Changes are listed in [CHANGELOG.md](CHANGELOG.md).

Türkçe dokümantasyon: [README.tr.md](README.tr.md).

## License

MIT — see [LICENSE](LICENSE).
