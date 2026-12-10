"""Turn an ambiguous locator result into a question a human can answer.

Locators (text, image, accessibility) already return every candidate. When the
caller wants to ask instead of refusing, these helpers build a short, readable
option list and a ``needs_choice`` payload. The list is what the MCP layer sends
to ``ask_user`` (or what the agent shows in its own question UI).
"""

from __future__ import annotations

from typing import Any

# Nine options keep a question scannable; more than that is a signal that the
# query itself needs narrowing.
MAX_OPTIONS = 9
MAX_LABEL = 60


def _position(candidate: dict) -> str:
    center = candidate.get("center")
    if isinstance(center, (list, tuple)) and len(center) == 2:
        return f" @ {int(center[0])},{int(center[1])}"
    return ""


def label(kind: str, candidate: dict) -> str:
    """One line a human can choose without seeing the screen again."""
    if kind == "ui":
        role = str(candidate.get("role") or "").strip()
        name = str(candidate.get("name") or candidate.get("value") or "").strip()
        base = f"{role}: {name}" if role and name else (role or name or "element")
    elif kind == "image":
        base = "icon match"
    else:
        base = str(candidate.get("text") or "").strip() or "text match"

    base = " ".join(base.split())
    if len(base) > MAX_LABEL:
        base = base[: MAX_LABEL - 3].rstrip() + "..."
    return base + _position(candidate)


def options(kind: str, candidates: list[dict], limit: int = MAX_OPTIONS) -> list[str]:
    """Keep labels unique: two rows with the same visible text get ``(#2)``."""
    seen: dict[str, int] = {}
    out: list[str] = []
    for candidate in candidates[: max(1, limit)]:
        text = label(kind, candidate)
        count = seen.get(text, 0) + 1
        seen[text] = count
        out.append(text if count == 1 else f"{text} (#{count})")
    return out


def needs_choice(
    question: str,
    kind: str,
    candidates: list[dict],
    *,
    limit: int = MAX_OPTIONS,
) -> dict[str, Any]:
    """A refusal that carries everything needed to ask and then retry."""
    opts = options(kind, candidates, limit=limit)
    payload: dict[str, Any] = {
        "kind": "needs_choice",
        "found": True,
        "ambiguous": True,
        "question": question,
        "options": opts,
        "candidates": candidates,
        "hint": "Ask the human which option to use, then retry with index=<n>. "
        "In an autonomous run, report the candidates instead of guessing.",
    }
    if len(candidates) > len(opts):
        payload["options_truncated"] = len(candidates) - len(opts)
    return payload
