"""Run JSON scenarios: repeatable end-to-end checks for a UI flow.

A scenario is a list of steps. Each step is an action plus its parameters.
The runner records PASS/FAIL per step and stops at the first failure unless
``continue_on_error`` is set.

Example::

    {
      "name": "notes save and verify",
      "defaults": {"timeout_s": 20},
      "steps": [
        {"action": "focus", "query": "Notes"},
        {"action": "click_text", "text": "New note"},
        {"action": "type", "text": "Release checklist"},
        {"action": "key", "combo": "ctrl+s"},
        {"action": "wait_for_text", "text": "Saved"},
        {"action": "assert_text", "text": "Release checklist"},
        {"action": "screenshot", "save": "snapshots/notes.png", "mark": "ocr"}
      ]
    }

Run it with ``gazegrip run scenario.json`` (add ``--json`` for machine output).
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import ops, ops_ui, ops_vision, ops_wait
from .context import Context

ACTIONS = (
    "focus",
    "move",
    "click",
    "scroll",
    "click_text",
    "click_image",
    "pick_text",
    "type",
    "key",
    "wait",
    "wait_until_stable",
    "wait_for_text",
    "wait_for_change",
    "wait_for_window",
    "wait_for_image",
    "assert_text",
    "assert_no_text",
    "assert_window",
    "assert_image",
    "ocr",
    "find_text",
    "screenshot",
    "windows",
    "ui_tree",
    "ui_find",
    "ui_click",
    "ui_set_value",
    "shell",
)


class ScenarioError(ValueError):
    """A malformed scenario file."""


def load_scenario(path: str | Path) -> dict:
    """Read and validate a scenario file."""
    file = Path(path).expanduser()
    if not file.is_file():
        raise ScenarioError(f"scenario not found: {file}")
    try:
        data = json.loads(file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ScenarioError(f"{file}: invalid JSON ({exc})") from exc
    return validate_scenario(data)


def validate_scenario(data: Any) -> dict:
    if not isinstance(data, dict):
        raise ScenarioError("scenario must be a JSON object")
    steps = data.get("steps")
    if not isinstance(steps, list) or not steps:
        raise ScenarioError("scenario needs a non-empty 'steps' list")
    for index, step in enumerate(steps, 1):
        if not isinstance(step, dict):
            raise ScenarioError(f"step {index} must be an object")
        action = step.get("action")
        if not action:
            raise ScenarioError(f"step {index} needs an 'action'")
        if action not in ACTIONS:
            raise ScenarioError(
                f"step {index}: unknown action '{action}'. "
                f"Valid actions: {', '.join(ACTIONS)}"
            )
    return data


def _need(step: dict, key: str) -> Any:
    if key not in step:
        raise ScenarioError(f"action '{step['action']}' needs '{key}'")
    return step[key]


def _result(action: str, step: dict, ctx: Context) -> tuple[bool, dict]:
    get = step.get

    if action == "focus":
        result = ops.window_focus(ctx, _need(step, "query"))
        return bool(result.get("found")), result

    if action == "move":
        return True, ops.mouse_move(ctx, _need(step, "x"), _need(step, "y"))

    if action == "click":
        result = ops.mouse_click(
            ctx,
            get("x"),
            get("y"),
            button=get("button", "left"),
            clicks=get("clicks", 1),
        )
        return True, result

    if action == "scroll":
        result = ops.mouse_scroll(
            ctx, dx=get("dx", 0), dy=get("dy", -3), x=get("x"), y=get("y")
        )
        return True, result

    if action == "click_text":
        result = ops_vision.click_text(
            ctx,
            _need(step, "text"),
            monitor=get("monitor", 0),
            region=get("region"),
            min_score=get("min_score", 0.6),
            button=get("button", "left"),
            clicks=get("clicks", 1),
            scale=get("scale", 1.0),
            engine=get("engine"),
            context=get("context"),
            context_score=get("context_score", 0.75),
            index=get("index"),
            require_unique=get("require_unique", False),
        )
        return bool(result.get("clicked")), result

    if action == "pick_text":
        result = ops_vision.pick_text(
            ctx,
            _need(step, "text"),
            monitor=get("monitor", 0),
            region=get("region"),
            min_score=get("min_score", 0.5),
            max_results=get("max_results", 5),
            scale=get("scale", 1.0),
            engine=get("engine"),
            context=get("context"),
            context_score=get("context_score", 0.75),
        )
        return bool(result.get("found")), result

    if action == "click_image":
        result = ops_vision.click_image(
            ctx,
            _need(step, "template_path"),
            monitor=get("monitor", 0),
            region=get("region"),
            threshold=get("threshold", 0.8),
            button=get("button", "left"),
            max_results=get("max_results", 5),
            index=get("index"),
            require_unique=get("require_unique", True),
        )
        return bool(result.get("clicked")), result

    if action == "type":
        result = ops.type_text(
            ctx,
            _need(step, "text"),
            method=get("method", "auto"),
            interval_ms=get("interval_ms", 0),
        )
        return True, result

    if action == "key":
        return True, ops.key_press(ctx, _need(step, "combo"))

    if action == "wait":
        return True, ops.wait(ctx, seconds=get("seconds", 1.0))

    if action == "wait_until_stable":
        result = ops_wait.wait_until_stable(
            ctx,
            monitor=get("monitor", 0),
            region=get("region"),
            timeout_s=get("timeout_s", 15.0),
            quiet_s=get("quiet_s", 0.8),
            threshold=get("threshold", 0.002),
        )
        return bool(result.get("satisfied")), result

    if action == "wait_for_text":
        result = ops_wait.wait_for_text(
            ctx,
            _need(step, "text"),
            timeout_s=get("timeout_s", 15.0),
            region=get("region"),
            monitor=get("monitor", 0),
            min_score=get("min_score", 0.5),
            scale=get("scale", 1.0),
            until=get("until", "appear"),
            engine=get("engine"),
            context=get("context"),
            context_score=get("context_score", 0.75),
        )
        return bool(result.get("satisfied")), result

    if action == "wait_for_change":
        result = ops_wait.wait_for_change(
            ctx,
            monitor=get("monitor", 0),
            region=get("region"),
            timeout_s=get("timeout_s", 15.0),
            threshold=get("threshold", 0.01),
        )
        return bool(result.get("satisfied")), result

    if action == "wait_for_window":
        result = ops_wait.wait_for_window(
            ctx,
            _need(step, "query"),
            timeout_s=get("timeout_s", 15.0),
            state=get("state", "focused"),
        )
        return bool(result.get("satisfied")), result

    if action == "wait_for_image":
        result = ops_wait.wait_for_image(
            ctx,
            _need(step, "template_path"),
            timeout_s=get("timeout_s", 15.0),
            region=get("region"),
            monitor=get("monitor", 0),
            threshold=get("threshold", 0.8),
        )
        return bool(result.get("satisfied")), result

    if action == "assert_text":
        result = ops_vision.find_text(
            ctx,
            _need(step, "text"),
            monitor=get("monitor", 0),
            region=get("region"),
            min_score=get("min_score", 0.5),
            max_results=get("max_results", 3),
            scale=get("scale", 1.0),
            engine=get("engine"),
            context=get("context"),
            context_score=get("context_score", 0.75),
        )
        return bool(result.get("found")), result

    if action == "assert_no_text":
        result = ops_vision.find_text(
            ctx,
            _need(step, "text"),
            monitor=get("monitor", 0),
            region=get("region"),
            min_score=get("min_score", 0.5),
            max_results=get("max_results", 1),
            scale=get("scale", 1.0),
            engine=get("engine"),
            context=get("context"),
            context_score=get("context_score", 0.75),
        )
        return not result.get("found"), result

    if action == "assert_window":
        result = ops_wait.wait_for_window(
            ctx,
            _need(step, "query"),
            timeout_s=get("timeout_s", 0.0),
            state=get("state", "exists"),
        )
        return bool(result.get("satisfied")), result

    if action == "assert_image":
        result = ops_vision.find_image(
            ctx,
            _need(step, "template_path"),
            monitor=get("monitor", 0),
            region=get("region"),
            threshold=get("threshold", 0.8),
            max_results=1,
        )
        return bool(result.get("found")), result

    if action == "ocr":
        result = ops_vision.ocr(
            ctx,
            monitor=get("monitor", 0),
            region=get("region"),
            min_score=get("min_score", 0.0),
            scale=get("scale", 1.0),
            enhance=get("enhance", False),
            engine=get("engine"),
        )
        return True, result

    if action == "find_text":
        result = ops_vision.find_text(
            ctx,
            _need(step, "text"),
            monitor=get("monitor", 0),
            region=get("region"),
            min_score=get("min_score", 0.5),
            max_results=get("max_results", 5),
            context=get("context"),
            context_score=get("context_score", 0.75),
        )
        return True, result

    if action == "screenshot":
        capture = ops.screenshot(
            ctx,
            monitor=get("monitor", 0),
            region=get("region"),
            max_width=get("max_width"),
            image_format=get("image_format", "png"),
            mark=get("mark"),
            mark_window=get("mark_window"),
            save=get("save"),
        )
        return True, capture.meta()

    if action == "windows":
        return True, ops.window_list(ctx)

    if action == "ui_tree":
        return True, ops_ui.ui_tree(
            ctx,
            window=get("window"),
            depth=get("depth", 4),
            max_nodes=get("max_nodes", 150),
            include_text=get("include_text", False),
        )

    if action == "ui_click":
        result = ops_ui.ui_click(
            ctx,
            query=get("query"),
            role=get("role"),
            window=get("window"),
            x=get("x"),
            y=get("y"),
            button=get("button", "left"),
            clicks=get("clicks", 1),
            min_score=get("min_score", 0.6),
            index=get("index"),
            require_unique=get("require_unique", True),
        )
        return bool(result.get("clicked")), result

    if action == "ui_find":
        result = ops_ui.ui_find(
            ctx,
            _need(step, "query"),
            role=get("role"),
            window=get("window"),
            min_score=get("min_score", 0.6),
            max_results=get("max_results", 5),
        )
        return bool(result.get("found")), result

    if action == "ui_set_value":
        result = ops_ui.ui_set_value(
            ctx,
            _need(step, "query"),
            _need(step, "text"),
            role=get("role"),
            window=get("window"),
            min_score=get("min_score", 0.6),
            require_unique=get("require_unique", True),
        )
        return bool(result.get("updated")), result

    if action == "shell":
        result = ops.shell_exec(
            ctx,
            _need(step, "command"),
            timeout_s=get("timeout_s", 30.0),
            cwd=get("cwd"),
        )
        return result.get("exit_code") == 0, result

    raise ScenarioError(f"unknown action '{action}'")


def _summarize(action: str, result: dict, limit: int = 40) -> dict:
    """Keep reports readable when an OCR step returns hundreds of blocks."""
    if action == "ocr" and isinstance(result.get("blocks"), list):
        blocks = result["blocks"]
        if len(blocks) > limit:
            trimmed = dict(result)
            trimmed["blocks"] = blocks[:limit]
            trimmed["truncated"] = len(blocks) - limit
            return trimmed
    return result


def run_scenario(
    ctx: Context,
    scenario: dict,
    *,
    continue_on_error: bool = False,
    on_step: Callable[[dict], None] | None = None,
) -> dict:
    """Execute a validated scenario and return a structured report."""
    scenario = validate_scenario(scenario)
    defaults = scenario.get("defaults") or {}
    if not isinstance(defaults, dict):
        raise ScenarioError("'defaults' must be an object")
    stop_on_failure = not (scenario.get("continue_on_error") or continue_on_error)

    steps = scenario["steps"]
    records: list[dict] = []
    started = time.monotonic()
    passed = failed = skipped = 0
    stopped = False

    for index, raw in enumerate(steps, 1):
        step = {**defaults, **raw}
        action = step["action"]
        optional = bool(step.get("optional", False))

        if stopped:
            record = {
                "index": index,
                "action": action,
                "description": step.get("description"),
                "ok": None,
                "skipped": True,
            }
            skipped += 1
            records.append(record)
            if on_step:
                on_step(record)
            continue

        step_started = time.monotonic()
        try:
            ok, result = _result(action, step, ctx)
            record = {
                "index": index,
                "action": action,
                "description": step.get("description"),
                "ok": bool(ok),
                "optional": optional,
                "elapsed_s": round(time.monotonic() - step_started, 3),
                "result": _summarize(action, result),
            }
        except Exception as exc:  # a step failure is data, not a crash
            record = {
                "index": index,
                "action": action,
                "description": step.get("description"),
                "ok": False,
                "optional": optional,
                "elapsed_s": round(time.monotonic() - step_started, 3),
                "error": f"{type(exc).__name__}: {exc}",
            }

        if record["ok"]:
            passed += 1
        elif optional:
            failed += 1
        else:
            failed += 1
            if stop_on_failure:
                stopped = True

        records.append(record)
        if on_step:
            on_step(record)

    hard_failures = [r for r in records if r.get("ok") is False and not r.get("optional")]
    return {
        "name": scenario.get("name") or "scenario",
        "ok": not hard_failures,
        "passed": passed,
        "failed": failed,
        "skipped": skipped,
        "elapsed_s": round(time.monotonic() - started, 3),
        "steps": records,
    }


def format_report(report: dict) -> str:
    """Human-readable PASS/FAIL lines, suitable for a terminal."""
    lines = [
        f"{report['name']}: {'PASS' if report['ok'] else 'FAIL'} "
        f"({report['passed']} passed, {report['failed']} failed, "
        f"{report['skipped']} skipped, {report['elapsed_s']}s)"
    ]
    for record in report["steps"]:
        if record.get("skipped"):
            mark = "SKIP"
        elif record.get("ok"):
            mark = "PASS"
        else:
            mark = "FAIL"
        description = record.get("description") or record["action"]
        line = f"  [{mark}] {record['index']:>2}. {description}"
        if record.get("error"):
            line += f"  -- {record['error']}"
        lines.append(line)
    return "\n".join(lines)
