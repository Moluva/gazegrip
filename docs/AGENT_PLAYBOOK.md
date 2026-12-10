# Agent playbook

Recipes for the situations where computer-use agents usually get stuck. The
short version: **look, settle, act on a specific thing, verify a distinctive
result.** Never guess when the screen shows two equally good candidates, and
never sleep when the state itself can tell you it is ready.

## The loop

1. `window_focus` the app, then `wait_for_window(state="focused")`.
2. `wait_until_stable` (or `wait_for_text` on the relevant region) before
   reading a menu that animates in.
3. Act with the most specific tool available: `ui_click` → `click_text` with
   `context` → keyboard → raw coordinates.
4. Verify with text that only the *result* would produce, then
   `screenshot(mark="ocr", save=...)` if a human may need to check.

## Ambiguity is the default case, not the exception

Two controls can share one label in any app:

- Slash commands from two bots that both register `/rank`.
- A dialog "Save" and the page's own "Save" behind it.
- The same close icon on every card in a list.
- Two text fields both labelled "Search".

OCR sees the agent's **own typed text** too, so `wait_for_text("rank")` returns
immediately and proves nothing. Fixed sleeps then make the run slow *and*
unreliable.

`context` is the general tool for text: it must appear on the **same visual
row**, not anywhere on screen. That is what distinguishes one menu line from an
identically labelled one.

## Worked example: Discord `/rank`

Field report: the agent typed `/rank`, waited a long time, two `/rank` entries
appeared, and it could not tell which one belonged to the Tatsu bot.

### Correct sequence

```text
window_focus("Discord")
wait_for_window("Discord", state="focused")
click_text("message")                          # focus the message box
type_text("/rank")
wait_for_text("/rank", context="Tatsu", timeout_s=5)
pick_text("/rank", context="Tatsu")             # expect ambiguous=false
click_text("/rank", context="Tatsu")
key_press("enter")
wait_for_text("Rank Card", timeout_s=30)        # the response, not the echo
screenshot(mark="ocr", save="snapshots/tatsu_rank.png")
```

Why this works:

- `context` is matched inside the same visual row. `"/rank"` + `"Tatsu"` only
  exists on Tatsu's suggestion, no matter how many other bots also have it.
- `pick_text` returns every candidate row with `text`, `center` and `bounds`.
  `ambiguous=true` means "do not click yet".
- `click_text` now defaults to `require_unique=true`: if the context did not
  narrow it down, the call refuses and shows the candidates instead of guessing.
- The final wait targets the answer (`Rank Card`, the username, a score) — not
  the word the agent itself typed.

### If the row does not show the bot name

Some clients only show the command description. Use `pick_text` and choose by
`index`, or `click_image` on the bot's avatar:

```text
pick_text("/rank")              # inspect candidates and their row text
click_text("/rank", index=1)    # deliberate choice, not a guess
```

Keyboard selection works too, but only after you know which row is correct:
`key_press("down")` moves the highlight, OCR the highlighted row's description,
then `key_press("enter")` once to insert the command and again to send.

## Same rule, other locators

### Images and repeated icons

```text
find_image("icons/close.png")        # count=5, ambiguous=true
click_image("icons/close.png", index=2)
# or narrow the search area first:
click_image("icons/close.png", region="900,0,400,600")
```

Narrowing `region` is usually faster *and* safer: template matching scans fewer
pixels, and the right match becomes unique by construction.

### Accessibility names

```text
ui_find("Save")                  # two candidates: Button and MenuItem
ui_click("Save", role="Button")  # role narrows it to one
ui_click("Save", index=0)        # or pick deliberately
```

`ui_click` and `ui_set_value` also default to `require_unique=true`. A disabled
duplicate does not block the enabled control.

### Ask when a human is present

A refusal already contains everything needed to ask: `question` and one option
per candidate.

```text
click_text("Save")                      # kind=needs_choice, nothing clicked
click_text("Save", on_ambiguous="ask")  # shows options, clicks the answer
ask_user("Which account?", ["work", "personal"])
```

Clients that implement MCP elicitation show the options natively. Otherwise the
call returns `kind="unsupported"` with the same options — ask in the chat, then
retry with `index=N`. In an unattended run, stop at the refusal: it is the
correct answer when nobody can choose.

### Plain text

```text
pick_text("Delete")
click_text("Delete", context="Draft")   # the row that also says "Draft"
```

If no word distinguishes the rows, use `index` from `pick_text` — and verify
afterwards, because position is the weakest signal.

## Menus and lists in general

- **Command palettes** (VS Code, browsers): type enough characters to make the
  intended row unique, then `wait_until_stable` before pressing Enter.
- **Tables and cards**: `find_text` returns `rows`; use the row's `bounds` to
  click the card body instead of an arbitrary word.
- **Animated panels**: `wait_until_stable(region=..., quiet_s=0.6)` before OCR.
  A half-drawn list is the usual source of missing or merged blocks.
- **Continuous animation** (spinners): wait for the spinner to *disappear*
  (`until="disappear"`) or for the result text, not for the screen to settle.

## Speed comes from state, not from sleeping

- `wait_for_*` returns on the first satisfied poll. There is no minimum sleep.
- Waits capture fresh frames but only re-run OCR when the pixels changed
  (`ocr_runs` in the reply), so `interval_s=0.2` is cheap.
- Locate → click → verify on an unchanged screen reuses one capture and one OCR
  pass (`cached: true`). Any input action invalidates it, so it cannot go stale
  across an action.
- If a tool says `cached: true` and you need a guaranteed fresh read, perform a
  harmless input (or wait for a change) and read again, or set
  `GAZEGRIP_CACHE_MS=0`.
- Verify inside the action: `click_text(..., expect_text="Rank Card")` returns
  `verified`, so the follow-up screenshot is unnecessary.
- Ask for proof without paying for it: `screenshot(save=..., include_image=false)`
  writes the file and sends no image.
- `ocr(compact=true)` returns `text@x,y` lines when you only need labels.

The measured numbers and a full checklist are in
[`docs/SPEED.md`](SPEED.md).

## Common mistakes

| Mistake | Why it fails | Do instead |
| --- | --- | --- |
| `wait(5)` after typing | either too short or wasted time | `wait_for_text` / `wait_until_stable` |
| waiting for your own input | OCR reads what you just typed | wait for the response's unique text |
| pressing Enter on a menu with 2 matches | sends the wrong command | `pick_text` + `context` / `index` |
| clicking the first fuzzy match | score 0.72 vs 0.71 is noise | default `require_unique=true`, inspect candidates |
| full-screen OCR for one small label | slow, noisy, tiny text | `region=` + `scale=2` |
| assuming a solid-colour template is usable | correlation has no anchor | crop an area with visible detail |

## Electron and Chromium apps

Discord, Slack and VS Code often expose empty accessibility panes. In those
apps OCR is the reliable path; check `find_text` first, then
`find_image` with a crop of the control, and use raw coordinates last.
