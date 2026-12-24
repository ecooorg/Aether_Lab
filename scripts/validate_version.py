#!/usr/bin/env python3
"""Validate Aether Lab's canonical root VERSION against package metadata."""
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
version = (root / "VERSION").read_text(encoding="utf-8")
if not re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)\n", version):
    raise SystemExit("VERSION must contain exactly one SemVer MAJOR.MINOR.PATCH value")
expected = version.strip()
source = (root / "polygon" / "__init__.py").read_text(encoding="utf-8")
if f'__version__ = "{expected}"' not in source:
    raise SystemExit("polygon.__version__ does not match root VERSION")
print(f"Aether_Lab version metadata valid: {expected}")
