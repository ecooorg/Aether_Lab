#!/usr/bin/env python3
"""Validate Lab root VERSION and package metadata source contracts."""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
raw = (ROOT / "VERSION").read_text(encoding="utf-8")
if not re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\n", raw):
    raise SystemExit("VERSION must contain exactly one SemVer MAJOR.MINOR.PATCH value")
project = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
if 'version = {file = ["VERSION"]}' not in project:
    raise SystemExit("Lab package metadata must read root VERSION directly")
if 'parents[1] / "VERSION"' not in (ROOT / "polygon/__init__.py").read_text(encoding="utf-8"):
    raise SystemExit("polygon runtime version must read root VERSION directly")
ace_init = (ROOT / "cognitive/ace/__init__.py").read_text(encoding="utf-8")
if 'parents[2] / "VERSION"' not in ace_init:
    raise SystemExit("ACE runtime version must read repository root VERSION")
print(f"Aether_Lab VERSION valid: {raw.strip()}")
