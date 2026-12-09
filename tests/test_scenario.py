"""Unit tests for the scenario format and runner (no screen required)."""

from __future__ import annotations

import pytest

from gazegrip.core.scenario import (
    ACTIONS,
    ScenarioError,
    run_scenario,
    validate_scenario,
)


class DummyContext:
    """Only used by steps that never touch a backend."""


def test_validate_accepts_a_minimal_scenario() -> None:
    data = {"name": "demo", "steps": [{"action": "wait", "seconds": 0}]}
    assert validate_scenario(data) is data


def test_validate_requires_steps() -> None:
    with pytest.raises(ScenarioError, match="steps"):
        validate_scenario({"name": "empty"})


def test_validate_rejects_unknown_action() -> None:
    with pytest.raises(ScenarioError, match="unknown action"):
        validate_scenario({"steps": [{"action": "teleport"}]})


def test_validate_rejects_missing_action() -> None:
    with pytest.raises(ScenarioError, match="action"):
        validate_scenario({"steps": [{"text": "no action"}]})


def test_every_documented_action_is_known() -> None:
    for action in ACTIONS:
        validate_scenario({"steps": [{"action": action}]})


def test_runner_reports_pass_for_wait() -> None:
    report = run_scenario(
        DummyContext(),  # type: ignore[arg-type]
        {"name": "wait", "steps": [{"action": "wait", "seconds": 0}]},
    )
    assert report["ok"] is True
    assert report["passed"] == 1
    assert report["steps"][0]["action"] == "wait"


def test_runner_stops_at_first_failure() -> None:
    report = run_scenario(
        DummyContext(),  # type: ignore[arg-type]
        {
            "name": "stops",
            "steps": [
                {"action": "focus"},  # missing 'query'
                {"action": "wait", "seconds": 0},
            ],
        },
    )
    assert report["ok"] is False
    assert report["failed"] == 1
    assert report["skipped"] == 1
    assert report["steps"][1]["skipped"] is True


def test_runner_can_continue_on_error() -> None:
    report = run_scenario(
        DummyContext(),  # type: ignore[arg-type]
        {
            "name": "keeps going",
            "steps": [
                {"action": "focus"},
                {"action": "wait", "seconds": 0},
            ],
        },
        continue_on_error=True,
    )
    assert report["ok"] is False
    assert report["passed"] == 1
    assert report["skipped"] == 0


def test_optional_steps_do_not_fail_the_scenario() -> None:
    report = run_scenario(
        DummyContext(),  # type: ignore[arg-type]
        {
            "name": "optional",
            "steps": [
                {"action": "focus", "optional": True},
                {"action": "wait", "seconds": 0},
            ],
        },
    )
    assert report["ok"] is True
    assert report["failed"] == 1
    assert report["passed"] == 1


def test_defaults_are_merged_into_steps() -> None:
    report = run_scenario(
        DummyContext(),  # type: ignore[arg-type]
        {
            "name": "defaults",
            "defaults": {"seconds": 0},
            "steps": [{"action": "wait"}],
        },
    )
    assert report["ok"] is True
