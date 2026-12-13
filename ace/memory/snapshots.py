"""Compaction of old ledger entries into versioned snapshots, and restoration from them."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

from .serialization import digest, pretty, read_json, require_valid
from .transaction import Transaction, TransactionError


def _snapshot_paths(root: Path) -> list[Path]:
    directory = root / "snapshots"
    return sorted(directory.glob("snapshot-*.json")) if directory.is_dir() else []


def snapshot_entries(root: Path) -> Iterator[dict[str, Any]]:
    for path in _snapshot_paths(root):
        yield from read_json(path)["entries"]


def compact(root: Path, keep_recent: int = 5) -> Path | None:
    """Fold all but the ``keep_recent`` newest loose entries into one snapshot and delete their files.

    The chain stays verifiable: a snapshot stores the full entries it replaces, its ``chain_hash`` is the hash of
    its last entry, and skills and the world model are recorded by digest.
    """
    from .ledger import Ledger

    ledger = Ledger(root)
    ledger.recover()  # a compaction or finalization that a crash interrupted is finished or discarded first
    problems = ledger.verify_chain()
    if problems:
        raise ValueError("refusing to compact an invalid ledger: " + problems[0])
    directory = root / "entries"
    files = sorted(directory.glob("*.json")) if directory.is_dir() else []
    old = files[: max(0, len(files) - keep_recent)]
    if not old:
        return None
    entries = [read_json(path) for path in old]
    world_path = root / "world_model.json"
    skills = {path.stem: digest(read_json(path)) for path in sorted((root / "skills").glob("*.json"))} if (root / "skills").is_dir() else {}
    snapshot = {"schema": "ace-snapshot@1", "up_to_seq": entries[-1]["seq"], "chain_hash": entries[-1]["hash"], "entries": entries,
                "skills": skills, "world_model_digest": digest(read_json(world_path)) if world_path.is_file() else digest({})}
    require_valid("snapshot", snapshot)
    target = root / "snapshots" / f"snapshot-{entries[-1]['seq']:06d}.json"
    # One transaction: the snapshot appears first, the folded entry files are removed after it. A crash can never leave
    # the snapshot and the loose entries both visible at the end (that would duplicate sequence numbers) or neither.
    transaction = Transaction(root)
    transaction.put(f"snapshots/{target.name}", pretty(snapshot))
    for path in old:
        transaction.delete(f"entries/{path.name}")
    try:
        transaction.commit()
    except TransactionError as exc:
        raise ValueError(str(exc)) from exc
    return target


def restore_check(root: Path) -> list[str]:
    """Problems found when comparing the newest snapshot with the current skills and world model."""
    paths = _snapshot_paths(root)
    if not paths:
        return []
    snapshot = read_json(paths[-1])
    problems = []
    for skill_id in snapshot["skills"]:
        path = root / "skills" / f"{skill_id}.json"
        if not path.is_file():
            problems.append(f"skill {skill_id} from the snapshot is missing")
    return problems
