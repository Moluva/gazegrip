"""Asking the human: elicitation, fallback, and the retry with the answer."""

from __future__ import annotations

import asyncio

from mcp.server.elicitation import AcceptedElicitation, DeclinedElicitation

from gazegrip.adapters.ask import ask_choice, match_index
from gazegrip.adapters.mcp_server import _ask_and_retry


class _Session:
    def __init__(self, supported: bool) -> None:
        self.supported = supported

    def check_client_capability(self, _capability) -> bool:
        return self.supported


class _RequestContext:
    def __init__(self, session: _Session) -> None:
        self.session = session


class FakeCtx:
    """Mimics the parts of mcp.server.fastmcp.Context that we use."""

    def __init__(
        self,
        *,
        supported: bool = True,
        answer: str | None = "second",
        action: str = "accept",
        raises: Exception | None = None,
    ) -> None:
        self.request_context = _RequestContext(_Session(supported))
        self.answer = answer
        self.action = action
        self.raises = raises
        self.calls = 0
        self.schema = None

    async def elicit(self, _message: str, schema):
        self.calls += 1
        self.schema = schema
        if self.raises is not None:
            raise self.raises
        if self.action == "decline":
            return DeclinedElicitation()
        if "choice" in schema.model_fields:
            return AcceptedElicitation(data=schema(choice=self.answer))
        return AcceptedElicitation(data=schema(answer=self.answer))


def run(coro):
    return asyncio.run(coro)


def test_match_index_accepts_exact_case_and_position() -> None:
    options = ["Button: Save @ 10,22", "MenuItem: Save @ 240,22"]

    assert match_index(options, "Button: Save @ 10,22") == 0
    assert match_index(options, "menuitem: save @ 240,22") == 1
    assert match_index(options, "2") == 1
    assert match_index(options, "something else") is None


def test_unsupported_client_is_told_to_ask_in_its_own_ui() -> None:
    ctx = FakeCtx(supported=False)

    result = run(ask_choice(ctx, "Which one?", ["a", "b"]))

    assert result["ok"] is False
    assert result["kind"] == "unsupported"
    assert result["options"] == ["a", "b"]
    assert ctx.calls == 0
    assert "index" in result["hint"]


def test_accepted_answer_maps_to_the_option_index() -> None:
    ctx = FakeCtx(answer="b")

    result = run(ask_choice(ctx, "Which one?", ["a", "b"]))

    assert result["ok"] is True
    assert result["choice"] == "b"
    assert result["index"] == 1
    assert ctx.schema.model_fields["choice"].json_schema_extra["enum"] == ["a", "b"]


def test_free_text_answer_has_no_index() -> None:
    ctx = FakeCtx(answer="none of these")

    result = run(ask_choice(ctx, "Which one?", ["a", "b"]))

    assert result["ok"] is True
    assert result["index"] is None
    assert result["free_text"] is True


def test_declined_question_is_not_an_answer() -> None:
    ctx = FakeCtx(action="decline")

    result = run(ask_choice(ctx, "Which one?", ["a", "b"]))

    assert result["ok"] is False
    assert result["kind"] == "declined"


def test_transport_failure_falls_back_instead_of_raising() -> None:
    ctx = FakeCtx(raises=RuntimeError("client does not support elicitation"))

    result = run(ask_choice(ctx, "Which one?", ["a", "b"]))

    assert result["ok"] is False
    assert result["kind"] == "unsupported"
    assert "RuntimeError" in result["error"]


def test_open_question_uses_a_free_text_field() -> None:
    ctx = FakeCtx(answer="Istanbul")

    result = run(ask_choice(ctx, "Which city?", []))

    assert result["ok"] is True
    assert result["choice"] == "Istanbul"
    assert "answer" in ctx.schema.model_fields


def test_ask_and_retry_acts_on_the_answer() -> None:
    ctx = FakeCtx(answer="b")
    refused = {
        "kind": "needs_choice",
        "question": "Which one?",
        "options": ["a", "b"],
    }
    seen = {}

    def retry(index: int) -> dict:
        seen["index"] = index
        return {"clicked": True, "at": [3, 4]}

    result = run(_ask_and_retry(ctx, refused, "ask", retry))

    assert seen["index"] == 1
    assert result["clicked"] is True
    assert result["answered"] == {"choice": "b", "index": 1}


def test_ask_and_retry_never_clicks_when_the_client_cannot_ask() -> None:
    ctx = FakeCtx(supported=False)
    refused = {
        "kind": "needs_choice",
        "question": "Which one?",
        "options": ["a", "b"],
    }

    result = run(_ask_and_retry(ctx, refused, "ask", lambda _index: {"clicked": True}))

    assert result["kind"] == "needs_choice"
    assert result["asked"]["kind"] == "unsupported"
    assert "clicked" not in result
