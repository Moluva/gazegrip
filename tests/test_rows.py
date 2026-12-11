"""Unit tests for visual row grouping and context-aware menu matching."""

from __future__ import annotations

from gazegrip.core.ops_vision import group_rows, match_rows
from gazegrip.vision import TextBlock


def _block(text: str, left: int, top: int, width: int, height: int) -> TextBlock:
    return TextBlock(text=text, score=1.0, left=left, top=top, width=width, height=height)


def _menu() -> list[TextBlock]:
    # Two menu rows that both say "Export"; only one carries the format word,
    # which is the kind of duplicate a command palette produces all the time.
    return [
        _block("Export", 100, 100, 50, 16),
        _block("PDF", 160, 101, 90, 14),
        _block("Photos", 500, 102, 45, 14),
        _block("Export", 100, 130, 50, 16),
        _block("PNG", 500, 131, 60, 14),
    ]


def test_group_rows_puts_same_line_blocks_together() -> None:
    rows = group_rows(_menu())
    assert len(rows) == 2
    assert rows[0]["text"].startswith("Export")
    assert "PDF" in rows[0]["text"]
    assert "PNG" in rows[1]["text"]


def test_group_rows_measures_the_whole_row() -> None:
    rows = group_rows(_menu())
    left, top, width, height = rows[0]["bounds"]
    assert left == 100
    assert top == 100
    assert width >= 445  # reaches the bot name at x=500
    assert height >= 16


def test_duplicate_labels_are_reported_as_ambiguous() -> None:
    rows = match_rows(_menu(), "Export")
    assert len(rows) == 2
    assert {row["text"] for row in rows} == {
        "Export PDF Photos",
        "Export PNG",
    }


def test_context_selects_the_row_with_the_format() -> None:
    rows = match_rows(_menu(), "Export", context="PDF")
    assert len(rows) == 1
    assert "PDF" in rows[0]["text"]
    assert "PNG" not in rows[0]["text"]
    assert rows[0]["context_matched"] is True


def test_context_is_case_insensitive() -> None:
    assert len(match_rows(_menu(), "Export", context="pdf")) == 1
    assert len(match_rows(_menu(), "Export", context="PDF")) == 1


def test_context_that_matches_nothing_returns_no_rows() -> None:
    assert match_rows(_menu(), "Export", context="NoSuchFormat") == []


def test_row_center_is_the_clickable_label_not_the_row_edge() -> None:
    rows = match_rows(_menu(), "Export", context="PDF")
    # The label "Export" is at x=100..150; its center must stay inside the label.
    assert 100 <= rows[0]["center"][0] <= 150


def test_min_score_filters_unrelated_text() -> None:
    rows = match_rows(_menu(), "unrelated", min_score=0.9)
    assert rows == []
