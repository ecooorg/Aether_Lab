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
# Files of other artifacts that are not stored (their hash and size stay in the manifest). ACE experiments carry the
# whole ACE state (world_model.json, 13 MB, and skills/), which data/ace-ledger already holds: 2.2 GB of copies on
# 2026-12-19. The Genesis Stage A matrix carries ~200 per-seed files per run; its summary and manifest are kept.
OBJECT_CAP_BYTES = 1_000_000  # larger single files are cumulative state kept elsewhere; budget 100 MB in total


def dropped(family: str, filename: str, size: int) -> str | None:
    """Why a file of an artifact is not stored, or None when it is stored."""
    if family == "ace-experiment" and (filename == "world_model.json" or filename.startswith("skills/")):
        return "ACE state: kept in data/ace-ledger"
    if family in ("genesis-population", "lab-submissions-history"):
        return "cumulative Genesis state: the newest copy is in data/evolution/genesis or the next artifact"
    if family == "stage-a-development-matrix" and filename not in (
        "matrix-summary.json",
        "stage-a-evidence-manifest.json",
    ):
        return "per-seed matrix file: the run summary and evidence manifest are kept"
    if size > OBJECT_CAP_BYTES:
        return f"over the {OBJECT_CAP_BYTES} byte object cap (size budget)"
    return None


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


def collapse(files: dict) -> dict:
    """Manifest entries of files that were not stored for the same reason, folded into one line per reason when
    there are more than 20 of them (the Stage A matrix lists ~200 per run)."""
    by_note: dict = {}
    for name, entry in files.items():
        if entry.get("note") and not entry.get("stored") and "slice" not in entry:
            by_note.setdefault(entry["note"], []).append(name)
    out = dict(files)
    for note, names in by_note.items():
        if len(names) > 20:
            out[f"_not_stored/{len(names)}-files"] = {
                "files": len(names),
                "bytes": sum(files[n].get("size", 0) for n in names),
                "note": note,
                "stored": False,
            }
            for name in names:
                del out[name]
    return out
