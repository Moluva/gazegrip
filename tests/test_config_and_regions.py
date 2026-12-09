"""Unit tests for region parsing and configuration defaults."""

from __future__ import annotations

import pytest

from gazegrip.config import load_config
from gazegrip.core.ops import parse_region


def test_parse_region_accepts_spaces() -> None:
    assert parse_region("1, 2, 3, 4") == (1, 2, 3, 4)


def test_parse_region_allows_empty() -> None:
    assert parse_region(None) is None
    assert parse_region("   ") is None


@pytest.mark.parametrize("bad", ["1,2,3", "1,2,3,x", "1,2,3,4,5"])
def test_parse_region_rejects_bad_values(bad: str) -> None:
    with pytest.raises(ValueError):
        parse_region(bad)


def test_config_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        "GAZEGRIP_HOME",
        "GAZEGRIP_SCOPES",
        "GAZEGRIP_APPROVAL",
        "GAZEGRIP_AUDIT",
        "GAZEGRIP_REDACT",
        "GAZEGRIP_SHELL_ALLOWLIST",
        "GAZEGRIP_MAX_CAPTURE_WIDTH",
    ):
        monkeypatch.delenv(name, raising=False)

    config = load_config()
    assert config.scopes == frozenset({"read", "input"})
    assert config.approval_mode == "prompt"
    assert config.audit is True
    assert config.redact is True
    assert config.shell_allowlist == ()
    assert config.max_capture_width == 1920
    assert config.home.name == ".gazegrip"


def test_config_reads_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GAZEGRIP_SCOPES", "read,input,system")
    monkeypatch.setenv("GAZEGRIP_APPROVAL", "auto")
    monkeypatch.setenv("GAZEGRIP_SHELL_ALLOWLIST", "git;python")
    monkeypatch.setenv("GAZEGRIP_MAX_CAPTURE_WIDTH", "1280")

    config = load_config()
    assert config.scopes == frozenset({"read", "input", "system"})
    assert config.approval_mode == "auto"
    assert config.shell_allowlist == ("git", "python")
    assert config.max_capture_width == 1280


def test_config_rejects_unknown_scope(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GAZEGRIP_SCOPES", "read,banana")
    with pytest.raises(ValueError, match="banana"):
        load_config()


def test_config_rejects_unknown_approval_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GAZEGRIP_APPROVAL", "sometimes")
    with pytest.raises(ValueError, match="GAZEGRIP_APPROVAL"):
        load_config()
