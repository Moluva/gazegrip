"""Debug helper: inspect the raw UIA tree of a window."""

from __future__ import annotations

import sys

import uiautomation as auto

auto.InitializeUIAutomationInCurrentThread()

query = sys.argv[1] if len(sys.argv) > 1 else None

if query:
    root = auto.WindowControl(searchDepth=1, SubName=query)
    if not root.Exists(2):
        print(f"window '{query}' not found")
        raise SystemExit(2)
else:
    root = auto.GetForegroundControl().GetTopLevelControl()

print("ROOT:", root.ControlTypeName, repr(root.Name), root.BoundingRectangle)


def walk(control, depth=0, limit=3):
    if depth > limit:
        return
    try:
        children = control.GetChildren()
    except Exception as exc:
        print(" " * depth * 2, "ERR", exc)
        return
    for child in children:
        try:
            rect = child.BoundingRectangle
            print(
                " " * depth * 2,
                f"{child.ControlTypeName:16s}",
                repr(child.Name)[:50],
                f"({rect.left},{rect.top},{rect.right - rect.left},{rect.bottom - rect.top})",
                "off" if child.IsOffscreen else "",
            )
        except Exception as exc:
            print(" " * depth * 2, "ERR", exc)
        walk(child, depth + 1, limit)


walk(root)
