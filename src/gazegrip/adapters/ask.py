"""Ask the human a question through MCP elicitation, with a safe fallback.

MCP clients that support ``elicitation`` show the question natively (a form with
the options as a list). Clients that do not are told so explicitly, so the agent
can ask in its own chat UI instead of hanging or guessing.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field, create_model

MAX_OPTIONS = 9


def _build_model(options: list[str]):
    if options:
        return create_model(
            "GazegripChoice",
            choice=(
                str,
                Field(
                    description="Pick one option",
                    json_schema_extra={"enum": options},
                ),
            ),
        )
    return create_model(
        "GazegripAnswer",
        answer=(str, Field(description="Type the answer")),
    )


def _supports(ctx: Any) -> bool:
    """False only when the client explicitly lacks the elicitation capability."""
    try:
        from mcp import types

        session = ctx.request_context.session
        return bool(
            session.check_client_capability(
                types.ClientCapabilities(elicitation=types.ElicitationCapability())
            )
        )
    except Exception:
        # Older clients/servers: try the request rather than refusing upfront.
        return True


def match_index(options: list[str], answer: str) -> int | None:
    """Map a free-text answer back to an option, if it is one."""
    text = " ".join(str(answer or "").split())
    if not text:
        return None
    for index, option in enumerate(options):
        if text == option or text.casefold() == option.casefold():
            return index
    if text.isdigit() and 1 <= int(text) <= len(options):
        return int(text) - 1
    matches = [
        index
        for index, option in enumerate(options)
        if option.casefold().startswith(text.casefold())
    ]
    return matches[0] if len(matches) == 1 else None


async def ask_choice(
    ctx: Any,
    question: str,
    options: list[str] | None = None,
    *,
    allow_free_text: bool = True,
) -> dict:
    """Ask one question; return the chosen option (and its index).

    ``index`` is what a caller passes back to ``click_text``/``ui_click`` etc.
    A free-text answer that is not one of the options returns ``index: None``.
    """
    opts = [str(option) for option in (options or []) if str(option).strip()]
    opts = opts[:MAX_OPTIONS]
    base = {"question": question, "options": opts}

    if ctx is None:
        return {
            "ok": False,
            "kind": "unsupported",
            **base,
            "hint": "No MCP context is available. Ask the user in your own chat "
            "UI, then retry the action with index=<n>.",
        }
    if not _supports(ctx):
        return {
            "ok": False,
            "kind": "unsupported",
            **base,
            "hint": "This client cannot show a server-side question. Ask the user "
            "in your own chat UI with these options, then retry with index=<n>.",
        }

    model = _build_model(opts)
    try:
        result = await ctx.elicit(question, model)
    except Exception as exc:  # capability race, transport error, client timeout
        return {
            "ok": False,
            "kind": "unsupported",
            **base,
            "error": f"{type(exc).__name__}: {exc}",
            "hint": "Elicitation failed. Ask the user in your own chat UI, then "
            "retry with index=<n>.",
        }

    action = getattr(result, "action", None)
    if action != "accept":
        return {
            "ok": False,
            "kind": "declined" if action == "decline" else "cancelled",
            **base,
        }

    data = getattr(result, "data", None)
    answer = getattr(data, "choice", None)
    if answer is None:
        answer = getattr(data, "answer", None)
    # Some clients return the enum member rather than its value.
    answer = getattr(answer, "value", answer)
    text = " ".join(str(answer or "").split())
    if not text:
        return {"ok": False, "kind": "empty", **base}

    return {
        "ok": True,
        "choice": text,
        "index": match_index(opts, text),
        "options": opts,
        "free_text": match_index(opts, text) is None and bool(allow_free_text),
    }
