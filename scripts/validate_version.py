#!/usr/bin/env python3
"""Validate Aether Lab's canonical root VERSION against package metadata."""
import re
import tomllib
from pathlib import Path

root = Path(__file__).resolve().parents[1]
raw = (root / "VERSION").read_text(encoding="utf-8")
if not re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)\n", raw):
    raise SystemExit("VERSION must contain exactly one SemVer MAJOR.MINOR.PATCH value")
expected = raw.strip()
source = (root / "polygon" / "__init__.py").read_text(encoding="utf-8")
if f'__version__ = "{expected}"' not in source:
    raise SystemExit("polygon.__version__ does not match root VERSION")
project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
if project["project"].get("dynamic") != ["version"]:
    raise SystemExit("pyproject.toml must keep project version dynamic")
if project["tool"]["setuptools"]["dynamic"]["version"] != {"attr": "polygon.__version__"}:
    raise SystemExit("pyproject.toml must derive package version from polygon.__version__")
print(f"Aether_Lab version metadata valid: {expected}")
