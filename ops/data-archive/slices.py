"""Slices of cumulative files and the retention rules that keep the Lab archive below its size budget.

Owner decision 2026-12-19: Aether_Lab as a whole stays below 100 MB (repository size on GitHub, history included).
Cumulative files (the agent memory database, the trial state) are not copied after every run: only one slice per day
is kept, xz-compressed, as ``data/slices/<repo>/<family>/<file>/<YYYY-MM-DD>.xz``, and old slices are thinned.

Retention (UTC days, ``today`` excluded from the daily tier): every slice of the last 3 days; the newest slice of each
ISO week up to 38 days old; the newest slice of each month beyond that; the newest slice of a file is never removed;
while all slices together exceed the budget the oldest removable slice goes first.
"""

from __future__ import annotations

import lzma
from datetime import date, datetime
from pathlib import Path

DAILY_DAYS = 3
WEEKLY_DAYS = 38
SLICE_ARTIFACTS = ("aether-test-evolution", "aether-accelerated-g3-g4")
SLICE_FILES = ("memory/memory.db", "aether-accelerated-memory.db", "state/test_evolution_trial.json")
# Log artifacts: the same logs are archived under data/logs, so these zips are not kept.
SKIP_ARTIFACTS = ("Capabilities", "Supply chain", "Structure", "ci-parts-logs")


def artifact_family(name: str) -> str:
    """Artifact name without its trailing run id: ``aether-test-evolution-123`` -> ``aether-test-evolution``."""
    head, _, tail = name.rpartition("-")
    return head if head and tail.isdigit() else name


def slice_dir(root: Path, repo: str, family: str, filename: str) -> Path:
    return root / "data" / "slices" / repo / family / filename.replace("/", "__")


def write_slice(directory: Path, day: str, data: bytes) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{day}.xz"
    path.write_bytes(lzma.compress(data, preset=9 | lzma.PRESET_EXTREME))
    return path


def read_slice(path: Path) -> bytes:
    return lzma.decompress(path.read_bytes())


def keep_days(days: list[str], today: date) -> set[str]:
    """Which of the slice days (YYYY-MM-DD) to keep for one file."""
    keep: set[str] = set()
    weeks: dict[tuple, str] = {}
    months: dict[tuple, str] = {}
    for text in sorted(days):
        day = datetime.strptime(text, "%Y-%m-%d").date()
        age = (today - day).days
        if age <= DAILY_DAYS:
            keep.add(text)
        elif age <= WEEKLY_DAYS:
            weeks[day.isocalendar()[:2]] = text
        else:
            months[(day.year, day.month)] = text
    keep.update(weeks.values())
    keep.update(months.values())
    if days:
        keep.add(max(days))
    return keep


def prune_slices(root: Path, today: date, budget_bytes: int) -> dict:
    base = root / "data" / "slices"
    removed = 0
    files: dict[Path, list[Path]] = {}
    if base.exists():
        for path in base.rglob("*.xz"):
            files.setdefault(path.parent, []).append(path)
    for paths in files.values():
        keep = keep_days([p.stem for p in paths], today)
        for path in paths:
            if path.stem not in keep:
                path.unlink()
                removed += 1
    remaining = (
        sorted(
            (p for p in base.rglob("*.xz") if p.stem != max(q.stem for q in p.parent.glob("*.xz"))),
            key=lambda p: p.stem,
        )
        if base.exists()
        else []
    )
    total = sum(p.stat().st_size for p in base.rglob("*.xz")) if base.exists() else 0
    for path in remaining:
        if total <= budget_bytes:
            break
        total -= path.stat().st_size
        path.unlink()
        removed += 1
    return {"slices_removed": removed, "slice_bytes": total}
