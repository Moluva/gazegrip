"""Permission gate: scopes plus per-action approval."""

from __future__ import annotations

import sys
from enum import Enum
from typing import Any

from .approval import request_approval
from .audit import AuditLog
from .config import Config


class Risk(str, Enum):
    """How dangerous an action is.

    SAFE   - read only, never prompts.
    NORMAL - reversible UI interaction, gated by the "input" scope only.
    RISKY  - shell / filesystem / destructive, always goes through approval.
    """

    SAFE = "safe"
    NORMAL = "normal"
    RISKY = "risky"


class SecurityError(PermissionError):
    """Raised when a scope is disabled or an action is not approved."""


class ApprovalRequired(PermissionError):
    """Raised when approval could not be obtained interactively."""

    def __init__(self, tool: str, summary: str, reason: str) -> None:
        super().__init__(reason)
        self.tool = tool
        self.summary = summary
        self.reason = reason


class Security:
    def __init__(self, config: Config, audit: AuditLog) -> None:
        self.config = config
        self.audit = audit

    def require(
        self,
        *,
        tool: str,
        scope: str,
        risk: Risk,
        summary: str,
        args: dict[str, Any] | None = None,
    ) -> None:
        if scope not in self.config.scopes:
            enabled = ", ".join(sorted(self.config.scopes)) or "(none)"
            self.audit.record(tool, args, "denied", f"scope '{scope}' disabled")
            raise SecurityError(
                f"Scope '{scope}' is disabled, so '{tool}' cannot run. "
                f"Enabled scopes: {enabled}. "
                f"Enable it with GAZEGRIP_SCOPES (e.g. GAZEGRIP_SCOPES=read,input,{scope})."
            )

        if risk is not Risk.RISKY:
            self.audit.record(tool, args, "allowed", summary)
            return

        decision = self._approve(tool, summary)
        if decision is True:
            self.audit.record(tool, args, "approved", summary)
            return

        if decision is None:
            self.audit.record(tool, args, "denied", "no approval UI available")
            raise ApprovalRequired(
                tool,
                summary,
                "This action needs explicit approval but no approval dialog is "
                "available. Re-run with GAZEGRIP_APPROVAL=auto (trusted machine) or "
                "approve from a desktop session.",
            )

        self.audit.record(tool, args, "denied", "user denied or timed out")
        raise SecurityError(f"Action '{tool}' was denied by the user.")

    def _approve(self, tool: str, summary: str) -> bool | None:
        mode = self.config.approval_mode
        if mode == "auto":
            return True
        if mode == "deny":
            return False
        # "prompt": only sensible on a desktop session.
        return request_approval(tool, summary, self.config.approval_timeout_s)


def describe_approval_mode(mode: str) -> str:
    return {
        "prompt": "risky actions ask you in a dialog",
        "auto": "risky actions run without asking (trusted machine only)",
        "deny": "risky actions are always refused",
    }.get(mode, mode)


IS_WINDOWS = sys.platform == "win32"
