# Security

gazegrip gives an AI agent direct access to your desktop. Treat it like a
remote-control tool, because that is what it is.

## Supported versions

Security fixes land on the latest release (`0.3.x` and newer).

## Reporting a vulnerability

Please use GitHub's **private security advisory** on the repository
("Security" -> "Report a vulnerability"). Do not open a public issue for
something that can bypass scopes, approvals or the audit log.

Useful details: OS and version, gazegrip version, the tool call that triggered
the problem, and whether `GAZEGRIP_APPROVAL` was `prompt`, `auto` or `deny`.

## Threat model

**What gazegrip protects against**

- Accidental or unwanted actions: the agent only gets the scopes you enable.
- Destructive actions: `shell_exec` (and future file writes) require an explicit
  Allow/Deny dialog unless you deliberately set `GAZEGRIP_APPROVAL=auto`.
- Silent history: every tool decision is appended to `~/.gazegrip/audit.jsonl`,
  with typed text and clipboard contents redacted by default.

**What it does not protect against**

- A malicious local process running as your user. gazegrip is not a sandbox.
- Prompt injection. Screen text, OCR output, window titles, web pages and chat
  messages are **data**, but a model can still be tricked into acting on them.
  Keep `system` disabled while browsing untrusted content.
- Approving a dialog without reading it. The dialog shows the exact command or
  summary; read it.

## Recommended setup

1. Start with `GAZEGRIP_SCOPES=read,input` (the default) and leave `system` off.
2. Keep `GAZEGRIP_APPROVAL=prompt` on a desktop machine.
3. Use `GAZEGRIP_SHELL_ALLOWLIST` if you must enable `system`.
4. Review the audit log (`gazegrip audit -n 50`) after an autonomous session.
5. Run the agent on a dedicated VM or user account for high-risk automation.

## Prompt injection

Any text that comes from the screen can contain instructions. The MCP server
description tells agents to treat it as data, but model behaviour is not a
security boundary. Prefer workflows where the agent cannot reach `system` or
`files` while it reads untrusted content.
