"""The shared contract of self-improvement outcomes; the research rounds that used this package are retired."""


from pathlib import Path

__version__ = (Path(__file__).resolve().parents[1] / "VERSION").read_text(encoding="utf-8").strip()
