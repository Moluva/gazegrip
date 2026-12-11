# gazegrip

**Eyes and hands for AI agents.**

[![PyPI](https://img.shields.io/pypi/v/gazegrip.svg)](https://pypi.org/project/gazegrip/)
[![Python](https://img.shields.io/pypi/pyversions/gazegrip.svg)](https://pypi.org/project/gazegrip/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![MCP](https://img.shields.io/badge/protocol-MCP-6f42c1.svg)](https://modelcontextprotocol.io)
[![GitHub](https://img.shields.io/badge/GitHub-Moluva%2Fgazegrip-181717?logo=github)](https://github.com/Moluva/gazegrip)
[![Discord](https://img.shields.io/badge/Discord-join%20the%20server-5865F2?logo=discord&logoColor=white)](https://discord.gg/M4sP3ytmFk)

English · [Türkçe](README.tr.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md) · [العربية](README.ar.md)

<p align="center">
  <a href="docs/images/gazegrip-demo.mp4"><img src="docs/images/gazegrip-demo.gif" width="900" alt="An AI agent opens Discord, picks the Moluva server, opens #general and marks 14 OCR boxes"></a>
</p>

*Eleven seconds, one text-only model: open Discord, find the server, read the channel, verify every box it marked. [Full-quality MP4](docs/images/gazegrip-demo.mp4).*

gazegrip is one local [MCP](https://modelcontextprotocol.io) server that lets an AI
agent see your screen and use your mouse, keyboard and windows. It runs on
Windows, macOS and Linux, on your machine, with no cloud service and no account.

The agent does not need a vision model. OCR returns text with coordinates, the
Windows accessibility tree returns named controls, and template matching finds
icons. A text-only model can still follow "click Save, wait for the dialog,
read the result".

```
[ AI agent ] ──MCP──> [ gazegrip ] ──> screen · mouse · keyboard · windows · clipboard
                                      OCR · accessibility tree · templates · shell
```

![An annotated screenshot from gazegrip](docs/demo.png)

*OCR blocks carry numbers, so the agent or a human can check the coordinates
before a click lands.*

## What it looks like

A game lobby is a normal target. The agent asks for the controls by name and
gets their real bounds back:

![A game lobby with five targets marked](docs/images/game-lobby.png)

*Play, Invite friend, the open party slot, the server name and the chat box.
Every box was measured from the element itself, not drawn by eye.*

The same lobby has two buttons labelled **Join**, one for a party invite and one
for an open match. Clicking the first match would be a coin flip:

![Two Join buttons and one question](docs/images/ambiguous-join.png)

*gazegrip returns both rows and asks which one. Nothing is clicked until the
answer arrives.*

Web pages work the same way. Here is this repository with every region mapped:

![The gazegrip repository page with every region marked](docs/images/github-repo.png)

*Header actions, tabs, the branch bar, the file list, the README, About, releases
and languages. The agent can pick any of them by label or by index.*

## Contents

- [Why gazegrip](#why-gazegrip)
- [Install](#install)
- [Connect your agent](#connect-your-agent)
- [A first run](#a-first-run)
- [Tools](#tools)
- [Waits that watch the screen](#waits-that-watch-the-screen)
- [When two controls share a name](#when-two-controls-share-a-name)
- [Speed and tokens](#speed-and-tokens)
- [Proof you can check](#proof-you-can-check)
- [Scenarios](#scenarios)
- [Live preview](#live-preview)
- [Coordinates](#coordinates)
- [Security](#security)
- [Platforms](#platforms)
- [OCR and languages](#ocr-and-languages)
- [Configuration](#configuration)
- [CLI](#cli)
- [How it is built](#how-it-is-built)
- [Limits](#limits)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)
- [License](#license)

## Why gazegrip

Most computer-use stacks assume a vision model. gazegrip assumes nothing:

| Layer | What the agent gets | Needs vision? |
| --- | --- | --- |
| Accessibility tree (Windows UIA) | Buttons, fields and menus by **name** and coordinates | no |
| OCR | Every line of text with a **clickable center** | no |
| Template matching | Icons and canvas controls by **image crop** | no |
| Screenshots | Pixels, plain or **annotated with numbered boxes** | optional |

The rest is built for unattended work rather than a demo:

- Locators report every candidate. An ambiguous target is refused, not guessed.
- Waits poll the real state instead of sleeping for a fixed number of seconds.
- One capture and one OCR pass can serve a locate, click and verify step.
- Text-first tools keep image tokens down; `include_image=false` writes proof
  for a human at zero image cost.
- Scopes and an approval dialog decide what the agent may do.
- The same server speaks MCP over stdio or HTTP to Claude Desktop, Cline, Roo,
  OpenCode, Cursor, or an agent you wrote yourself.
- Nothing leaves the machine and no telemetry is collected.

## Install

Python 3.10 or newer. [uv](https://docs.astral.sh/uv/) is the shortest path:

```bash
# run without installing
uvx gazegrip serve

# or install a command
pipx install gazegrip
gazegrip doctor
```

Before the first PyPI release you can run from the repository:

```bash
uvx --from git+https://github.com/Moluva/gazegrip gazegrip serve
```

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

`pip install gazegrip` works the same way if you prefer pip.

## Connect your agent

The command is always `uvx gazegrip serve` over stdio. `GAZEGRIP_SCOPES` in the
environment chooses the permissions.

**Claude Desktop** uses `claude_desktop_config.json` in
`~/Library/Application Support/Claude/` on macOS or `%APPDATA%\Claude\` on
Windows:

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

On Windows, if the client cannot find `uvx`, give it the full path to `uvx.exe`.

**Cline and Roo** read `cline_mcp_settings.json` with the same `mcpServers`
shape.

**OpenCode** reads `~/.config/opencode/opencode.jsonc`:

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

**Cursor** reads `~/.cursor/mcp.json`, or `.cursor/mcp.json` inside a project.

For any other client: use `uvx` with the arguments `["gazegrip", "serve"]`, or
run `gazegrip serve --http --port 8000` to expose streamable HTTP (and SSE where
the transport is unsupported) on `127.0.0.1`.

## A first run

A small loop that types into an editor and checks the result:

```
screen_info()                         # display layout, once
window_focus("Notepad")               # bring the editor forward
type_text("Release checklist")        # type
key_press("ctrl+s")                   # open Save As
wait_for_window("Save As", state="visible")
click_text("Save")                    # OCR finds the button, clicks its center
wait_for_text("Release checklist")    # the text is back on screen
screenshot(mark="ocr", save="proof.png")
```

The agent instructions in the MCP handshake teach this order:

1. `window_focus` and `key_press`: keyboard shortcuts are the most reliable path.
2. `ui_tree`, `ui_click` and `ui_set_value`: target elements by name.
3. `find_text` and `click_text`: OCR when there is no accessible name.
4. `find_image` and `click_image`: icons and canvas UIs.
5. `mouse_click`: raw coordinates, last resort.

## Tools

There are 33 tools, all available over MCP. Perception tools need the `read`
scope, input tools need `input`, and `shell_exec` needs `system`.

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
| `ui_tree` | Accessibility tree with names, roles and coordinates |
| `ui_find` | Elements by fuzzy name, each with role and bounds |
| `ocr` | All text on screen with scores and centers; `compact=true` returns `text@x,y` lines |
| `find_text` | Locate text; returns match scores, row text and centers |
| `pick_text` | List the rows that match a label and flag them as ambiguous |
| `find_image` | Locate a template crop; returns every match |
| `wait_for_text` | Block until text appears or disappears; `context=` narrows it to one row |
| `wait_for_change` | Block until pixels change |
| `wait_for_window` | Block until a window exists, is visible or is focused |
| `wait_for_image` | Block until a template appears |
| `wait_until_stable` | Block until the screen or region stops animating |

### Human in the loop

| Tool | What it does |
| --- | --- |
| `ask_user` | Ask a question with up to 9 options; uses elicitation when the client supports it, otherwise returns the options |

### Input (input)

| Tool | What it does |
| --- | --- |
| `mouse_move` | Move the cursor |
| `mouse_click` | Click, double-click, any button |
| `mouse_drag` | Press, move, release |
| `mouse_scroll` | Wheel, optionally at a position |
| `type_text` | Type or paste text, Unicode-safe |
| `key_press` | `enter`, `ctrl+s`, `alt+tab` and similar |
| `window_focus` | Bring a window to the foreground |
| `clipboard_write` | Replace clipboard text |
| `ui_click` | Click by element name, with UIA invoke when possible; refuses duplicates; `on_ambiguous="ask"`, `expect_text=` |
| `ui_set_value` | Fill a field by accessible name; refuses duplicates; `on_ambiguous="ask"` |
| `click_text` | OCR find and click; `context=`, `index=`, `require_unique=`, `on_ambiguous="ask"`, `expect_text=` |
| `click_image` | Template find and click; `index=`, `require_unique=`, `on_ambiguous="ask"`, `expect_text=` |

### System

| Tool | What it does |
| --- | --- |
| `shell_exec` | Run a command; needs the `system` scope and always asks for approval |

`wait` is available for fixed delays when nothing else fits.

## Waits that watch the screen

Fixed sleeps are the usual cause of flaky UI automation. These tools poll the
state and return as soon as it changes:

```json
{ "action": "wait_for_text", "text": "Saved", "timeout_s": 15 }
{ "action": "wait_for_text", "text": "Export", "context": "PDF", "timeout_s": 5 }
{ "action": "wait_until_stable", "region": "0,0,600,400", "quiet_s": 0.6 }
{ "action": "wait_for_change", "region": "0,0,600,200", "threshold": 0.02 }
{ "action": "wait_for_window", "query": "Notepad", "state": "focused" }
{ "action": "wait_for_image", "template_path": "icons/ok.png" }
```

On timeout they return `ok: false, kind: "timeout"` with `elapsed_s` and
`attempts`, so the agent can adapt instead of guessing.

`wait_until_stable` is the one for a panel or menu that is still animating. It
returns once the picture has been quiet for `quiet_s` seconds, which prevents a
half-drawn list from producing a missing or merged OCR block. Waits capture a
fresh frame every interval but only re-run OCR when the pixels changed
(`ocr_runs` in the reply), so `interval_s=0.2` stays cheap.

## When two controls share a name

Every interface can show the same label twice: a Save button in a dialog and
another on the page behind it, two Search fields, a close icon repeated on every
card, two Join buttons in one lobby. Picking the first match is a guess.

Locators return the candidates instead of hiding them:

```python
pick_text("Export")                    # found=True, ambiguous=True, two rows
pick_text("Export", context="PDF")     # one row: the one that also says PDF
ui_find("Save")                        # two candidates with roles and bounds
find_image("icons/close.png")          # every place the icon appears
```

Then act on a specific one:

```python
click_text("Export", context="PDF")    # context must be on the same visual row
click_image("icons/close.png", index=2)
ui_click("Save", index=0)              # accessible name plus a deliberate index
```

- `click_text`, `click_image`, `ui_click` and `ui_set_value` default to
  `require_unique=true`. When several distinct targets match they refuse, return
  `candidates`, and change nothing. Set `require_unique=false` only when any
  match is acceptable.
- `context` is matched inside the **same visual row**, which separates two menu
  entries with identical labels. `index=N` picks a candidate when no
  distinguishing text exists.
- `find_text` returns `rows`, `find_image` returns every match, and `ui_find`
  returns each element with role and bounds, so a caller can choose before it
  clicks.
- A keyboard shortcut, a type-to-filter box or an accessible name is still the
  better target when one is available.

When a person is there, ask instead of deciding for them. A refusal carries
`kind="needs_choice"` and a ready question with one option per candidate:

```python
click_text("Export")                     # refuses, options: both rows
click_text("Export", on_ambiguous="ask") # asks, then clicks the answer
ask_user("Which account?", ["work", "personal"])
```

`on_ambiguous="ask"` and `ask_user` use MCP elicitation when the client supports
it. Otherwise they return the options so the agent can ask in its own chat UI
and retry with `index=N`. With nobody to ask, the refusal is the correct result.

The full recipe, including keyboard navigation and Electron caveats, is in
[`docs/AGENT_PLAYBOOK.md`](docs/AGENT_PLAYBOOK.md).

## Speed and tokens

Accuracy and speed only fight when every check re-reads the whole screen.
gazegrip keeps one capture and one OCR pass alive for `GAZEGRIP_CACHE_MS`
(default 1000 ms):

- `pick_text` → `click_text` → `find_text` on an unchanged screen reuse the same
  OCR result and return `cached: true`. Any input action (click, key, type,
  scroll, focus) drops it immediately.
- Waits always capture a fresh frame, but skip OCR while the pixels are
  unchanged.
- A wait returns on the first satisfied poll. There is no minimum sleep.

Set `GAZEGRIP_CACHE_MS=0` to disable reuse and always read a fresh frame.

### Spend perception, not turns

A screenshot is an image the model pays for on every later message. Text is
nearly free. On a 1080p desktop, a 1400 px screenshot costs about 1,470 tokens,
800 px about 480, a card-sized crop about 230, and the same region as OCR text
about 200.

- Read text first with `find_text`, `pick_text`, `ocr(region=...)` or `ui_find`.
- Take a screenshot for layout, appearance or proof, not before and after every
  action. Crop with `region=` and cap with `max_width=800..1024`.
- `screenshot(save="proof.png", include_image=false)` writes proof for a human
  without sending the image to the model.
- `ocr(compact=true)` returns `text@x,y` lines instead of full blocks.
- `click_text(..., expect_text="Exported")` locates, clicks and verifies in one
  call, and `verified` is the evidence.
- `ask_user` and `on_ambiguous="ask"` turn a tie into one question instead of a
  guess.

The measured numbers and the honest limits of OCR are in
[`docs/SPEED.md`](docs/SPEED.md).

## Proof you can check

Ask for numbered boxes around everything OCR or the UI tree found:

```python
screenshot(mark="ocr", save="evidence.png")
```

Each box carries its index, and `ocr` or `ui_tree` return the same text and
coordinates. A person, or a vision model, can confirm that the agent is about to
click the right thing.

From the CLI:

```bash
gazegrip snapshot evidence.png --mark ocr
gazegrip snapshot ui.png --mark ui --window "Notepad"
```

## Scenarios

A scenario is a JSON file of steps with assertions. Run it once, keep it in the
repository, and run it again after every change:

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

`--json` gives a machine-readable report, and `--continue-on-error` keeps going
after a failure. A step can be marked `"optional": true`. Actions cover focus,
mouse, keyboard, OCR, waits, assertions, screenshots, the UI tree and shell; the
list is in `ACTIONS` in
[`src/gazegrip/core/scenario.py`](src/gazegrip/core/scenario.py).

The runnable example is [`examples/notepad.json`](examples/notepad.json).

## Live preview

Watch what the agent sees, with the cursor position and the focused window:

```bash
gazegrip watch                  # http://127.0.0.1:8765
gazegrip serve --preview        # MCP server and live preview together
```

The stream is MJPEG at 5 fps by default. `/snapshot.jpg` returns one frame and
`/state` returns JSON.

## Coordinates

All coordinates are absolute virtual-desktop pixels, with the origin at the
top-left of the primary display. Negative values are valid on multi-monitor
setups.

- `monitor=0` captures every display; `monitor=1..n` captures one.
- A capture may be downscaled to save tokens. The response includes `left`,
  `top`, `width`, `height` and `scale`:

```
screen_x = left + image_x / scale
screen_y = top  + image_y / scale
```

- Results from `ui_tree`, `find_text`, `ocr` and `find_image` already carry
  absolute `center` and `bounds`, so no scaling is needed.

## Security

Permission scopes are set with `GAZEGRIP_SCOPES` (default `read,input`):

| Scope | Grants |
| --- | --- |
| `read` | Screenshots, window list, clipboard read, OCR, UI tree |
| `input` | Mouse, keyboard, clipboard write, window focus |
| `system` | Shell commands, always with approval |
| `files` | File operations (reserved) |

Approval behaviour is set with `GAZEGRIP_APPROVAL`:

- `prompt` (default): risky actions show a desktop Allow/Deny dialog.
- `auto`: run without asking, for trusted machines.
- `deny`: refuse risky actions.

Every decision is appended to `~/.gazegrip/audit.jsonl`. Typed text and clipboard
contents are redacted by default; `GAZEGRIP_REDACT=0` turns that off.
`GAZEGRIP_SHELL_ALLOWLIST` restricts `shell_exec` to command prefixes.

> Text on screen is untrusted input. An agent that can read a web page and run
> shell commands can be tricked into running something. Keep `system` disabled
> while browsing untrusted content, and read the approval dialog. See
> [SECURITY.md](SECURITY.md).

## Platforms

| Feature | Windows | macOS | Linux (X11) |
| --- | --- | --- | --- |
| Screen capture | ✅ | ✅ | ✅ |
| Mouse and keyboard | ✅ | ✅ | ✅ |
| Window list and focus | ✅ Win32 | ✅ with `pyobjc-framework-Quartz` | ✅ `wmctrl` or `xdotool` |
| Accessibility tree | ✅ UI Automation | - | - |
| OCR | ✅ Windows OCR + RapidOCR | ✅ RapidOCR | ✅ RapidOCR |
| Live preview | ✅ | ✅ | ✅ |

Notes:

- **macOS** needs Screen Recording and Accessibility permission for the app that
  launches gazegrip. Install `pyobjc-framework-Quartz` for window enumeration;
  plain `uvx` does not include it.
- **Linux** under Wayland restricts global input and capture to XWayland. Use an
  X11 session, or the compositor's portal, for full coverage.
- **Windows**: a non-elevated agent cannot type into elevated windows (UIPI),
  and the UAC secure desktop cannot be touched by design.

## OCR and languages

gazegrip picks the best engine automatically (`GAZEGRIP_OCR_ENGINE=auto`):

1. **Windows OCR** (`Windows.Media.Ocr`) reads every installed language pack,
   with full Unicode: Turkish, Cyrillic, Greek, Arabic, Japanese, Korean, Chinese
   and more. No model download. Add languages in *Settings → Time & language*.
2. **RapidOCR** (bundled PP-OCR ONNX) works on macOS and Linux and as a fallback.
   Its dictionary is Chinese and English, so accents may be dropped
   (`bağlılık` becomes `baglllik`). Matching is accent-insensitive, so searches
   still work.

Check what you have:

```bash
gazegrip doctor | grep -A4 '"ocr"'
```

For small UI text in menus, badges and cards, upscale and boost contrast:

```
ocr(region="...", scale=2, enhance=True)
```

`scale` upscales before recognition and maps coordinates back. `enhance` applies
CLAHE contrast normalization. RapidOCR can be pointed at custom models with
`GAZEGRIP_OCR_REC_MODEL`, `GAZEGRIP_OCR_KEYS` and `GAZEGRIP_OCR_DET_MODEL`.

## Configuration

Every setting is an environment variable with a safe default.

| Variable | Default | Meaning |
| --- | --- | --- |
| `GAZEGRIP_HOME` | `~/.gazegrip` | Audit log directory |
| `GAZEGRIP_SCOPES` | `read,input` | Enabled permission scopes |
| `GAZEGRIP_APPROVAL` | `prompt` | `prompt`, `auto` or `deny` |
| `GAZEGRIP_APPROVAL_TIMEOUT` | `120` | Dialog timeout in seconds |
| `GAZEGRIP_AUDIT` | `1` | Write the JSONL audit log |
| `GAZEGRIP_REDACT` | `1` | Redact text and clipboard arguments |
| `GAZEGRIP_SHELL_ALLOWLIST` | empty | `;`-separated command prefixes |
| `GAZEGRIP_MAX_CAPTURE_WIDTH` | `1920` | Default downscale limit |
| `GAZEGRIP_MAX_OUTPUT_CHARS` | `20000` | Tool output truncation |
| `GAZEGRIP_OCR_ENGINE` | `auto` | `auto`, `winrt` or `rapidocr` |
| `GAZEGRIP_OCR_LANG` | system | Force a Windows OCR language tag, for example `tr` |

## CLI

```bash
gazegrip serve [--http] [--host H] [--port P] [--preview [PORT]]
gazegrip doctor
gazegrip snapshot shot.png [--monitor N] [--region x,y,w,h] [--max-width N]
                          [--mark ocr|ui|auto] [--window QUERY]
gazegrip windows
gazegrip focus "Notepad"
gazegrip ui [--window QUERY] [--depth N] [--max-nodes N] [--text]
gazegrip ocr [--monitor N] [--region x,y,w,h] [--min-score F]
             [--scale F] [--enhance] [--engine auto|winrt|rapidocr]
gazegrip run scenario.json [--json] [--continue-on-error]
gazegrip watch [--host H] [--port P] [--fps N] [--max-width N] [--no-browser]
gazegrip audit [-n N]
```

## How it is built

```
src/gazegrip/
├── adapters/mcp_server.py   MCP tools and agent instructions (the only protocol layer)
├── core/
│   ├── ops.py               capture, windows, pointer, keyboard, clipboard, shell
│   ├── ops_ui.py            accessibility actions
│   ├── ops_vision.py        OCR search, template matching, click helpers
│   ├── ops_wait.py          wait_for_* polling primitives
│   ├── scenario.py          JSON scenario runner
│   └── context.py           wires backends together with lazy imports
├── platforms/
│   ├── base.py              protocol and value types
│   ├── capture_mss.py       cross-platform screen capture
│   ├── input_pynput.py      mouse and keyboard
│   ├── windows.py           Win32 windows, DPI, foreground lock
│   ├── uia_windows.py       UI Automation tree
│   ├── macos.py             Quartz and osascript
│   └── linux.py             wmctrl and xdotool
├── vision/
│   ├── __init__.py          engine selection, encode/decode, templates
│   ├── winrt_ocr.py         Windows OCR backend
│   └── annotate.py          numbered overlays
├── cli.py                   serve | doctor | snapshot | run | watch | …
├── watch.py                 MJPEG preview server
├── security.py              scopes and risk gate
├── approval.py              tkinter Allow/Deny dialog
├── audit.py                 JSONL log with redaction
└── config.py                environment-driven settings
```

Design rules:

- The core never imports a protocol. MCP, the CLI and scenarios all call the
  same functions.
- OS-specific imports are lazy or platform-gated, so headless CI stays green.
- Every capability goes through `security.require` exactly once.
- Screen text is data, never instructions.

## Limits

- **Electron and Chromium apps** (VS Code, Slack, Teams) often expose empty UIA
  panes. OCR is the reliable path there.
- **Accessibility trees** are Windows-only for now. macOS AX and Linux AT-SPI
  are on the roadmap.
- **Windows OCR** needs the language pack installed. Without it, RapidOCR's Latin
  coverage is used. The `winsdk` wheel currently stops at Python 3.12, so on
  Python 3.13 Windows gazegrip uses RapidOCR automatically.
- **Elevated windows** cannot be automated from a non-elevated process (UIPI),
  and the UAC secure desktop cannot be controlled.
- **Wayland** limits global capture and input. Use X11 or a portal.
- **macOS** needs Screen Recording and Accessibility permissions, and `pyobjc`
  for window enumeration.
- This is **not a sandbox**. It is a local automation tool for a user who can
  already control the machine.

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `screenshot` is black | macOS Screen Recording permission, or Wayland restrictions |
| `window_focus` returns `focused: false` | same integrity level; the foreground lock fix needs the latest version |
| OCR finds nothing | install a Windows language pack, or try `scale=2, enhance=True` |
| OCR drops accents | expected with RapidOCR; install Windows OCR or a Latin model |
| `ui_tree` returns empty panes | Electron app; use `find_text` or `click_text` |
| `shell_exec` denied | enable the `system` scope and approve the dialog, or set `GAZEGRIP_APPROVAL=auto` |
| MCP client shows no tools | run the command manually: `uvx gazegrip serve` |
| Timeouts everywhere | use `wait_for_*` with a realistic `timeout_s` and read `elapsed_s` |

Run `gazegrip doctor` first. It checks screen, cursor, windows, clipboard and OCR
in one shot.

## Contributing

Bug reports and pull requests are welcome. Start with
[CONTRIBUTING.md](CONTRIBUTING.md), and send security issues through a private
advisory ([SECURITY.md](SECURITY.md)). Changes are listed in
[CHANGELOG.md](CHANGELOG.md).

Questions, screenshots of what you are automating, and feature ideas are welcome
on the [Discord server](https://discord.gg/M4sP3ytmFk).

## License

MIT. See [LICENSE](LICENSE).

---

English · [Türkçe](README.tr.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md) · [العربية](README.ar.md)
