"""Option building: a refusal must be answerable without seeing the screen."""

from __future__ import annotations

from gazegrip.core.choices import MAX_OPTIONS, label, needs_choice, options


def test_text_label_keeps_the_visible_word_and_position() -> None:
    row = {"text": "/rank  Rank Card  Tatsu", "center": [125, 108]}

    assert label("text", row) == "/rank Rank Card Tatsu @ 125,108"


def test_ui_label_names_the_role() -> None:
    element = {"role": "Button", "name": "Save", "center": [50, 22]}

    assert label("ui", element) == "Button: Save @ 50,22"


def test_image_label_is_readable_without_the_template() -> None:
    match = {"center": [170, 25], "score": 0.97}

    assert label("image", match) == "icon match @ 170,25"


def test_duplicate_labels_are_numbered() -> None:
    rows = [
        {"text": "Close", "center": [10, 10]},
        {"text": "Close", "center": [10, 10]},
    ]

    listed = options("text", rows)

    assert len(listed) == 2
    assert listed[0] != listed[1]
    assert listed[1].endswith("(#2)")


def test_same_word_at_different_positions_stays_distinct() -> None:
    rows = [
        {"text": "Close", "center": [10, 10]},
        {"text": "Close", "center": [210, 10]},
    ]

    listed = options("text", rows)

    assert listed == ["Close @ 10,10", "Close @ 210,10"]


def test_long_rows_are_truncated_but_still_distinct() -> None:
    rows = [
        {"text": "x" * 200, "center": [1, 1]},
        {"text": "y" * 200, "center": [2, 2]},
    ]

    listed = options("text", rows)

    assert len(listed[0]) <= 80
    assert listed[0] != listed[1]


def test_needs_choice_carries_everything_needed_to_ask_and_retry() -> None:
    rows = [{"text": "A", "center": [1, 2]}, {"text": "B", "center": [3, 4]}]

    payload = needs_choice("Which one?", "text", rows)

    assert payload["kind"] == "needs_choice"
    assert payload["question"] == "Which one?"
    assert payload["options"] == ["A @ 1,2", "B @ 3,4"]
    assert payload["candidates"] == rows
    assert payload["ambiguous"] is True
    assert "index" in payload["hint"]


def test_options_are_capped_so_a_question_stays_scannable() -> None:
    rows = [{"text": f"row {n}", "center": [n, n]} for n in range(20)]

    listed = options("text", rows)

    assert len(listed) == MAX_OPTIONS


def test_truncation_is_reported() -> None:
    rows = [{"text": f"row {n}", "center": [n, n]} for n in range(20)]

    payload = needs_choice("Which one?", "text", rows)

    assert payload["options_truncated"] == 20 - MAX_OPTIONS
