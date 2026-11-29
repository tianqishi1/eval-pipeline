#!/usr/bin/env python3
"""AGENTS.md attention budget (deer-flow style): root <=150 lines, nested <=100 lines.
Agents read these files on every task; every line costs attention."""
import sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
bad = []
for p in sorted(root.rglob("AGENTS.md")):
    if any(part in {".git", ".venv", "node_modules", "__pycache__"} for part in p.parts):
        continue
    n = len(p.read_text(encoding="utf-8-sig").splitlines())
    limit = 150 if p.parent == root else 100
    status = "ok" if n <= limit else "OVER"
    print(f"  [{status}] {p.relative_to(root)}: {n}/{limit} lines")
    if n > limit:
        bad.append(str(p.relative_to(root)))
if bad:
    print("AGENTS.md budget exceeded:", bad)
    sys.exit(1)
