#!/usr/bin/env python3
"""Validate the sole canonical Aether Lab version file."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
raw = (ROOT / "VERSION").read_text(encoding="utf-8")
if not re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\n", raw):
    raise SystemExit("VERSION must contain exactly one SemVer MAJOR.MINOR.PATCH value")
print(f"Aether_Lab VERSION valid: {raw.strip()}")
