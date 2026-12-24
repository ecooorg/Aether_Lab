"""Aether Cognitive Engine (ACE): a symbolic-first, CPU-only, verifiable skill-learning research system."""

from pathlib import Path

__version__ = (Path(__file__).resolve().parents[2] / "VERSION").read_text(encoding="utf-8").strip()
