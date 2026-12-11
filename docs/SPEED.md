# Speed and token budget

Agents get slow and expensive for two reasons: they **look with images when text
would do**, and they **spend turns** re-sending the whole conversation. Both are
avoidable without giving up accuracy.

These numbers were measured on a 1920x1080 Windows desktop with the WinRT OCR
engine. Image cost is approximate: `width * height / 750` tokens, the usual
vision tokenisation.

| Call | Time | Approx. tokens |
| --- | --- | --- |
| `screenshot` at 1400 px wide | 116 ms | ~1,470 |
| `screenshot` at 800 px wide | 58 ms | ~480 |
| `screenshot` of a 640x270 region | 40 ms | ~230 |
| `ocr` of a region, text only | 50 ms | ~200 |
| `find_text` (3 matches) | 150 ms | ~150 |
| `ocr(compact=true)`, 74 lines | 50 ms | ~600 |
| `screenshot(include_image=false)` | 60 ms | **0** |

## The rule

**Read text for content, an image for appearance, and never sleep.**

- Need to know *what* is on screen or *where* it is? `find_text`, `pick_text`,
  `ocr(region=...)`, `ui_find`. They return text and coordinates.
- Need to know *how it looks* (icon-only button, highlighted row, colour,
  stylised numeral, canvas)? One cropped, downscaled image.
- Need proof for a human? `screenshot(save="proof.png", include_image=false)`:
  the file is written, the model never receives the pixels.

## Why turns matter more than images

Every turn re-sends the conversation. An image added on turn 2 is paid again on
turns 3..N (prompt caching discounts it, but it still occupies the context
window). A ten-turn run with eight full screenshots spends roughly 12k image
tokens before any reasoning.

Fold verification into the action instead:

```text
# four turns, two screenshots
find_text("Export")
screenshot()
mouse_click(450, 720)
screenshot()

# one turn, no image
click_text("Export", context="PDF", expect_text="Exported", timeout_s=10)
```

`expect_text` waits for the result and sets `verified: true|false`. The agent
needs no follow-up screenshot to know the click worked.

## Asking instead of guessing

When a locator is ambiguous and a human is present, the cheapest correct move is
a question, not a coin flip:

```text
click_text("Save")                      # kind=needs_choice, nothing clicked
click_text("Save", on_ambiguous="ask")  # shows options; clicks the answer
ask_user("Which account?", ["work", "personal"])
```

`ask_user` uses MCP elicitation when the client supports it. Otherwise it
returns `kind="unsupported"` with the same options, so the agent can ask in its
own chat UI and retry with `index=N`. In a fully autonomous run, nobody answers:
the refusal and its candidates are the correct result.

## Honest limits

Text cannot see everything. Low-contrast, stylised graphics (a large `#1`
badge) may be unreadable by OCR at every scale. That is the case for one small
crop, and for saying "I could not read it" instead of inventing a value. Reading
the same field at two scales and comparing is a cheap way to catch misreads
(`+0 rep` vs `40 rep`).

## Checklist

- [ ] Did I use `find_text` / `ui_find` / `ocr(region=...)` before a screenshot?
- [ ] Is the screenshot cropped and at most ~1000 px wide?
- [ ] Is this image for me, or only for a human? If human, use `include_image=false`.
- [ ] Does the action already verify itself (`expect_text`)?
- [ ] Did I wait on state (`wait_for_*`) instead of `wait(seconds)`?
- [ ] If the target is ambiguous, did I ask or refuse, and never pick at random?
