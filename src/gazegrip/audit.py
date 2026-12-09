"""Append-only JSONL audit log for every tool decision."""

from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from typing import Any

# Argument keys whose values may contain secrets and are redacted by default.
_REDACT_KEYS = ("text", "content", "clipboard", "password", "secret", "token")


class AuditLog:
    def __init__(self, path: Path, *, redact: bool = True, enabled: bool = True) -> None:
        self.path = path
        self.redact = redact
        self.enabled = enabled
        self._lock = threading.Lock()

    def record(
        self,
        tool: str,
        args: dict[str, Any] | None,
        decision: str,
        detail: str = "",
    ) -> None:
        if not self.enabled:
            return
        entry = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "tool": tool,
            "decision": decision,
            "detail": str(detail)[:400],
            "args": self._sanitize(args or {}),
        }
        line = json.dumps(entry, ensure_ascii=False)
        with self._lock:
            try:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                with self.path.open("a", encoding="utf-8") as fh:
                    fh.write(line + "\n")
            except OSError:
                # Logging must never break a tool call.
                pass

    def _sanitize(self, args: dict[str, Any]) -> dict[str, Any]:
        if not self.redact:
            return args
        clean: dict[str, Any] = {}
        for key, value in args.items():
            if any(token in key.lower() for token in _REDACT_KEYS):
                if isinstance(value, str):
                    clean[key] = f"<redacted:{len(value)} chars>"
                else:
                    clean[key] = "<redacted>"
            else:
                clean[key] = value
        return clean

    def tail(self, limit: int = 20) -> list[dict]:
        if not self.path.exists():
            return []
        with self._lock:
            try:
                lines = self.path.read_text(encoding="utf-8").splitlines()
            except OSError:
                return []
        entries: list[dict] = []
        for line in lines[-max(1, limit):]:
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return entries
