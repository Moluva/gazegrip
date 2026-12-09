"""Command line entry point: ``gazegrip serve|doctor|snapshot|windows|audit``."""

from __future__ import annotations

import argparse
import json
import platform
import sys
import webbrowser
from pathlib import Path

from . import __version__
from .config import load_config
from .core import ops, ops_ui, ops_vision
from .core.context import build_context


def _cmd_serve(args: argparse.Namespace) -> int:
    from .adapters.mcp_server import create_server

    ctx = build_context(load_config())

    if args.preview:
        from .watch import WatchServer

        watch = WatchServer(ctx, port=args.preview).start()
        print(f"gazegrip live view: {watch.url}", file=sys.stderr)

    server = create_server(ctx, host=args.host, port=args.port or 8000)

    if args.http:
        transport = "streamable-http"
        try:
            server.run(transport=transport)  # type: ignore[arg-type]
        except (TypeError, ValueError):
            server.run(transport="sse")  # type: ignore[arg-type]
        return 0

    server.run()
    return 0


def _cmd_watch(args: argparse.Namespace) -> int:
    from .watch import WatchServer

    ctx = build_context(load_config())
    if "read" not in ctx.config.scopes:
        print("gazegrip: the 'read' scope is required for the live view", file=sys.stderr)
        return 2

    server = WatchServer(
        ctx,
        host=args.host,
        port=args.port,
        fps=args.fps,
        max_width=args.max_width,
    )
    print(f"gazegrip live view: {server.url}   (Ctrl+C to stop)")
    if not args.no_browser:
        try:
            webbrowser.open(server.url)
        except Exception:
            pass
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.stop()
    return 0


def _cmd_ui(args: argparse.Namespace) -> int:
    ctx = build_context(load_config())
    result = ops_ui.ui_tree(
        ctx,
        window=args.window,
        depth=args.depth,
        max_nodes=args.max_nodes,
        include_text=args.text,
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def _cmd_ocr(args: argparse.Namespace) -> int:
    ctx = build_context(load_config())
    result = ops_vision.ocr(
        ctx,
        monitor=args.monitor,
        region=args.region,
        min_score=args.min_score,
        scale=args.scale,
        enhance=args.enhance,
        engine=args.engine,
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    from .core import scenario as scenario_mod

    ctx = build_context(load_config())
    data = scenario_mod.load_scenario(args.path)
    report = scenario_mod.run_scenario(
        ctx, data, continue_on_error=args.continue_on_error
    )
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(scenario_mod.format_report(report))
    return 0 if report["ok"] else 1


def _cmd_doctor(_args: argparse.Namespace) -> int:
    config = load_config()
    report: dict = {
        "version": __version__,
        "platform": sys.platform,
        "python": platform.python_version(),
        "config": config.describe(),
        "checks": {},
    }

    try:
        ctx = build_context(config)
    except Exception as exc:  # pragma: no cover - startup diagnostics
        report["checks"]["context"] = {"ok": False, "error": str(exc)}
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 1

    from .vision import engine_report

    for name, probe in (
        ("screen", lambda: [d.as_dict() for d in ctx.screen.displays()]),
        (
            "cursor",
            lambda: dict(zip(("x", "y"), ctx.pointer.position(), strict=True)),
        ),
        ("windows", lambda: [w.as_dict() for w in ctx.windows.list()[:10]]),
        ("clipboard", lambda: ctx.clipboard.read()[:60]),
        ("ocr", engine_report),
    ):
        try:
            report["checks"][name] = {"ok": True, "value": probe()}
        except Exception as exc:
            report["checks"][name] = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}

    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


def _cmd_snapshot(args: argparse.Namespace) -> int:
    ctx = build_context(load_config())
    capture = ops.screenshot(
        ctx,
        monitor=args.monitor,
        region=args.region,
        max_width=args.max_width,
        mark=args.mark,
        mark_window=args.window,
    )
    target = Path(args.path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(capture.data)
    print(json.dumps({"path": str(target), **capture.meta()}, indent=2, ensure_ascii=False))
    return 0


def _cmd_windows(_args: argparse.Namespace) -> int:
    ctx = build_context(load_config())
    print(json.dumps(ops.window_list(ctx), indent=2, ensure_ascii=False))
    return 0


def _cmd_focus(args: argparse.Namespace) -> int:
    ctx = build_context(load_config())
    print(
        json.dumps(
            ops.window_focus(ctx, args.query), indent=2, ensure_ascii=False
        )
    )
    return 0


def _cmd_audit(args: argparse.Namespace) -> int:
    ctx = build_context(load_config())
    print(json.dumps(ops.audit_tail(ctx, args.limit), indent=2, ensure_ascii=False))
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gazegrip",
        description="Let any AI agent see and control this computer over MCP.",
    )
    parser.add_argument("--version", action="version", version=f"gazegrip {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    serve = subparsers.add_parser("serve", help="run the MCP server (stdio by default)")
    serve.add_argument("--http", action="store_true", help="serve over HTTP instead of stdio")
    serve.add_argument("--host", default="127.0.0.1", help="HTTP bind address")
    serve.add_argument("--port", type=int, default=8000, help="HTTP port")
    serve.add_argument(
        "--preview",
        nargs="?",
        const=8765,
        type=int,
        default=None,
        help="also start the live preview (optionally on a custom port)",
    )
    serve.set_defaults(func=_cmd_serve)

    doctor = subparsers.add_parser("doctor", help="check backends and print diagnostics")
    doctor.set_defaults(func=_cmd_doctor)

    snapshot = subparsers.add_parser("snapshot", help="save a screenshot to a file")
    snapshot.add_argument("path")
    snapshot.add_argument("--monitor", type=int, default=0)
    snapshot.add_argument("--region", default=None, help="x,y,width,height")
    snapshot.add_argument("--max-width", type=int, default=None)
    snapshot.add_argument(
        "--mark",
        choices=["ocr", "ui", "auto"],
        default=None,
        help="draw numbered OCR/accessibility boxes",
    )
    snapshot.add_argument(
        "--window", default=None, help="window to mark when --mark=ui"
    )
    snapshot.set_defaults(func=_cmd_snapshot)

    windows = subparsers.add_parser("windows", help="list open windows")
    windows.set_defaults(func=_cmd_windows)

    focus = subparsers.add_parser("focus", help="bring a window to the foreground")
    focus.add_argument("query", help="case-insensitive title or process match")
    focus.set_defaults(func=_cmd_focus)

    audit = subparsers.add_parser("audit", help="show recent audit entries")
    audit.add_argument("-n", "--limit", type=int, default=20)
    audit.set_defaults(func=_cmd_audit)

    watch = subparsers.add_parser("watch", help="live screen preview in the browser")
    watch.add_argument("--host", default="127.0.0.1")
    watch.add_argument("--port", type=int, default=8765)
    watch.add_argument("--fps", type=int, default=5)
    watch.add_argument("--max-width", type=int, default=1280)
    watch.add_argument("--no-browser", action="store_true")
    watch.set_defaults(func=_cmd_watch)

    ui = subparsers.add_parser("ui", help="print the accessibility tree")
    ui.add_argument("--window", default=None)
    ui.add_argument("--depth", type=int, default=4)
    ui.add_argument("--max-nodes", type=int, default=150)
    ui.add_argument("--text", action="store_true", help="include text nodes")
    ui.set_defaults(func=_cmd_ui)

    ocr = subparsers.add_parser("ocr", help="run OCR and print text blocks")
    ocr.add_argument("--monitor", type=int, default=0)
    ocr.add_argument("--region", default=None, help="x,y,width,height")
    ocr.add_argument("--min-score", type=float, default=0.0)
    ocr.add_argument("--scale", type=float, default=1.0, help="upscale before OCR")
    ocr.add_argument("--enhance", action="store_true", help="boost local contrast")
    ocr.add_argument(
        "--engine", choices=["auto", "winrt", "rapidocr"], default=None
    )
    ocr.set_defaults(func=_cmd_ocr)

    run = subparsers.add_parser("run", help="run a JSON scenario and report PASS/FAIL")
    run.add_argument("path", help="scenario JSON file")
    run.add_argument("--json", action="store_true", help="machine-readable report")
    run.add_argument(
        "--continue-on-error",
        action="store_true",
        help="keep going after a failed step",
    )
    run.set_defaults(func=_cmd_run)

    return parser


def main(argv: list[str] | None = None) -> int:
    try:  # make Turkish / emoji window titles print correctly on cp1254 consoles
        if sys.stdout.encoding and sys.stdout.encoding.lower() not in {"utf-8", "utf8"}:
            sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:
        pass

    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except KeyboardInterrupt:
        return 130
    except Exception as exc:
        print(f"gazegrip: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
