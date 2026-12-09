"""Runtime configuration, driven by environment variables.

Every setting has a safe default so the server can start with zero config.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

# Permission scopes. A scope must be explicitly enabled before any tool that
# needs it is allowed to run.
SCOPES = ("read", "input", "system", "files")

# How risky actions are approved: "prompt" (GUI dialog), "auto" (allow), "deny".
APPROVAL_MODES = ("prompt", "auto", "deny")


def _home() -> Path:
    raw = os.environ.get("GAZEGRIP_HOME")
    return Path(raw).expanduser() if raw else Path.home() / ".gazegrip"


def _bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def _int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


@dataclass(frozen=True)
class Config:
    home: Path
    scopes: frozenset[str]
    approval_mode: str
    approval_timeout_s: float
    audit: bool
    redact: bool
    shell_allowlist: tuple[str, ...]
    max_capture_width: int
    max_output_chars: int

    def describe(self) -> dict:
        return {
            "scopes": sorted(self.scopes),
            "approval_mode": self.approval_mode,
            "approval_timeout_s": self.approval_timeout_s,
            "audit": self.audit,
            "audit_file": str(self.home / "audit.jsonl"),
            "shell_allowlist": list(self.shell_allowlist),
            "max_capture_width": self.max_capture_width,
        }


def load_config() -> Config:
    raw_scopes = os.environ.get("GAZEGRIP_SCOPES", "read,input")
    scopes = frozenset(part.strip().lower() for part in raw_scopes.split(",") if part.strip())
    unknown = scopes - set(SCOPES)
    if unknown:
        raise ValueError(
            f"Unknown scope(s) in GAZEGRIP_SCOPES: {', '.join(sorted(unknown))}. "
            f"Valid: {', '.join(SCOPES)}"
        )

    mode = os.environ.get("GAZEGRIP_APPROVAL", "prompt").strip().lower()
    if mode not in APPROVAL_MODES:
        raise ValueError(f"GAZEGRIP_APPROVAL must be one of: {', '.join(APPROVAL_MODES)}")

    allowlist = tuple(
        part.strip()
        for part in os.environ.get("GAZEGRIP_SHELL_ALLOWLIST", "").split(";")
        if part.strip()
    )

    return Config(
        home=_home(),
        scopes=scopes,
        approval_mode=mode,
        approval_timeout_s=_float("GAZEGRIP_APPROVAL_TIMEOUT", 120.0),
        audit=_bool("GAZEGRIP_AUDIT", True),
        redact=_bool("GAZEGRIP_REDACT", True),
        shell_allowlist=allowlist,
        max_capture_width=_int("GAZEGRIP_MAX_CAPTURE_WIDTH", 1920),
        max_output_chars=_int("GAZEGRIP_MAX_OUTPUT_CHARS", 20000),
    )
