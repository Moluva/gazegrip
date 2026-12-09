"""Local approval dialog for risky actions.

Uses tkinter (stdlib) so there is no extra dependency. If no GUI is available
(headless server, macOS main-thread rules) this returns ``None`` and the caller
must fall back to a safe default.
"""

from __future__ import annotations

import threading

_dialog_lock = threading.Lock()


def request_approval(tool_name: str, summary: str, timeout_s: float) -> bool | None:
    """Show a modal Allow/Deny dialog.

    Returns True (allow), False (deny/timeout), or None if no GUI is usable.
    """
    try:
        import tkinter as tk
        from tkinter import messagebox  # noqa: F401  (import check only)
    except Exception:
        return None

    # One dialog at a time; parallel tool calls queue up.
    with _dialog_lock:
        try:
            root = tk.Tk()
        except Exception:
            return None

        result = {"value": False}

        try:
            root.title("gazegrip - approval required")
            root.attributes("-topmost", True)
            root.resizable(False, False)

            pad = 16
            frame = tk.Frame(root, padx=pad, pady=pad)
            frame.pack(fill="both", expand=True)

            header = tk.Label(
                frame,
                text=f"An AI agent wants to run:  {tool_name}",
                font=("Segoe UI", 10, "bold"),
                anchor="w",
                justify="left",
            )
            header.pack(fill="x")

            body = tk.Label(
                frame,
                text=summary or "(no details)",
                wraplength=460,
                justify="left",
                anchor="w",
                fg="#333333",
            )
            body.pack(fill="x", pady=(8, 4))

            note = tk.Label(
                frame,
                text=f"Auto-denies in {int(timeout_s)}s.",
                fg="#888888",
                font=("Segoe UI", 8),
                anchor="w",
            )
            note.pack(fill="x")

            buttons = tk.Frame(frame)
            buttons.pack(fill="x", pady=(12, 0))

            def allow() -> None:
                result["value"] = True
                root.destroy()

            def deny() -> None:
                result["value"] = False
                root.destroy()

            tk.Button(buttons, text="Deny", width=10, command=deny).pack(side="right", padx=(8, 0))
            tk.Button(
                buttons, text="Allow", width=10, command=allow, default="active"
            ).pack(side="right")

            root.bind("<Return>", lambda _e: allow())
            root.bind("<Escape>", lambda _e: deny())
            root.after(int(max(1.0, timeout_s) * 1000), deny)

            # Center on screen.
            root.update_idletasks()
            w, h = root.winfo_width(), root.winfo_height()
            x = (root.winfo_screenwidth() - w) // 2
            y = (root.winfo_screenheight() - h) // 3
            root.geometry(f"+{max(0, x)}+{max(0, y)}")
            root.lift()
            root.focus_force()
            root.mainloop()
        except Exception:
            result["value"] = False
        finally:
            try:
                root.destroy()
            except Exception:
                pass

        return result["value"]
