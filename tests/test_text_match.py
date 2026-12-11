"""Unit tests for the OCR text matcher (no screen required)."""

from __future__ import annotations

from gazegrip.core.ops_vision import match_score, normalize


def test_normalize_turkish_and_case() -> None:
    assert normalize("Bağlılık SORUSU") == "baglilik sorusu"
    assert normalize("İKİNCİ el") == "ikinci el"
    assert normalize("  çok   fazla   boşluk  ") == "cok fazla bosluk"


def test_normalize_keeps_other_scripts() -> None:
    assert normalize("Привет МИР") == "привет мир"
    assert normalize("日本語") == "日本語"


def test_match_score_levels() -> None:
    assert match_score("rank", "rank") == 1.0
    assert match_score("export", "viewing export log") == 0.9
    assert match_score("viewing export log", "export log") == 0.8


def test_match_score_uses_ocr_confidence_for_fuzzy_matches() -> None:
    good = match_score("gazegrip", "gazegrlp", ocr_score=1.0)
    noisy = match_score("gazegrip", "gazegrlp", ocr_score=0.5)
    assert 0 < noisy < good <= 1


def test_match_score_never_exceeds_one() -> None:
    assert match_score("abc", "abcd", ocr_score=2.0) <= 1.0
    assert match_score("abc", "") == 0.0
