"""Reads a frozen pack and refuses one that differs from its published manifest."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).parent
SHOWN, EXTRA = 12, 3


@dataclass(frozen=True)
class Entry:
    id: str
    use: str
    family: str
    terms: tuple[int, ...]


def manifest(version: str = "1") -> dict:
    return json.loads((HERE / f"manifest-{version}.json").read_text(encoding="utf-8"))


def version_of(folder: Path) -> str:
    """The version a pack folder claims; ``load`` then holds every file to the published manifest of that version."""
    return json.loads((folder / "manifest.json").read_text(encoding="utf-8"))["pack"]


def load(folder: Path, part: str, version: str | None = None, uses: Iterable[str] | None = None) -> dict[str, Entry]:
    """Entries of one part (``practice``, ``tuning`` or ``final``), by number."""
    data = (folder / f"{part}.jsonl").read_bytes()
    version = version or version_of(folder)
    if hashlib.sha256(data).hexdigest() != manifest(version)["files"][f"{part}.jsonl"]["sha256"]:
        raise ValueError(f"{part}.jsonl is not the frozen pack {version}")
    wanted = None if uses is None else frozenset(uses)
    entries = {}
    for line in data.decode().splitlines():
        row = json.loads(line)
        if wanted is None or row["use"] in wanted:
            entries[row["id"]] = Entry(row["id"], row["use"], row["family"], tuple(row["terms"]))
    return entries
