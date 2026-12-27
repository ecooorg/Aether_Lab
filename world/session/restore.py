"""Seals a half's memory, restores it and rehearses that the agent goes on from it (steps 04.2 and 04.6).

A snapshot is the memory folder beside a list of its files with their SHA-256. A restore that finds a changed, missing
or added file is refused, and nothing is left behind: the target appears whole or not at all.

``rehearse`` plays one session from the memory as it lies and one from a restored copy and compares their boards. It
loads agent code and needs no secret.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import tempfile
from collections.abc import Sequence
from pathlib import Path

from world.pack.load import Entry, load
from world.session import board as boards
from world.session.halves import load as load_half
from world.session.run import session

SCHEMA = "world-snapshot@1"
LIST = "snapshot.json"


class Damaged(ValueError):
    """The snapshot is not what was sealed."""


def files_of(folder: Path) -> dict[str, str]:
    found = {}
    for path in sorted(folder.rglob("*")):
        if path.is_symlink():
            raise Damaged(f"{path.name} is a link")
        name = path.relative_to(folder).as_posix()
        if path.is_file() and name != LIST:
            found[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return found


def seal(memory: Path, out: Path) -> None:
    """Copies the memory to ``out``, which must not exist yet, and lists its files."""
    if not memory.is_dir() or out.exists():
        raise Damaged("nothing to seal, or the place is taken")
    shutil.copytree(memory, out, ignore=shutil.ignore_patterns(LIST))
    listing = {"schema": SCHEMA, "files": files_of(out)}
    (out / LIST).write_text(json.dumps(listing, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def verify(snapshot: Path) -> None:
    try:
        listing = json.loads((snapshot / LIST).read_text(encoding="utf-8"))
        sealed = dict(listing["files"]) if listing["schema"] == SCHEMA else None
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise Damaged(f"the list of files cannot be read: {error}") from None
    if sealed is None:
        raise Damaged("not a snapshot of this kind")
    found = files_of(snapshot)
    wrong = sorted(name for name in {*sealed, *found} if sealed.get(name) != found.get(name))
    if wrong:
        raise Damaged(f"changed, missing or added: {', '.join(wrong[:5])}")


def restore(snapshot: Path, target: Path) -> None:
    """Puts the memory back at ``target``, which must not exist yet."""
    if target.exists():
        raise Damaged("the place is taken")
    verify(snapshot)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as work:
        made = Path(work) / "memory"
        shutil.copytree(snapshot, made, ignore=shutil.ignore_patterns(LIST))
        made.rename(target)


def digest(folders: Sequence[Path], memories: Sequence[Path], entries: Sequence[Entry], **settings: int) -> str:
    """The board of one session of the two halves, started from these memories."""
    halves = [load_half(half, folder, memory, 1)
              for half, folder, memory in zip(("genesis", "reverse"), folders, memories, strict=True)]
    return boards.digest(session(*halves, entries, number=1, **settings).board.messages)


def rehearse(folders: Sequence[Path], entries: Sequence[Entry], **settings: int) -> str:
    """Seals both memories, restores them elsewhere and plays one session from each; returns the common board."""
    with tempfile.TemporaryDirectory() as work:
        restored = []
        for number, folder in enumerate(folders):
            sealed, back = Path(work) / f"sealed-{number}", Path(work) / f"back-{number}"
            seal(folder / "memory", sealed)
            restore(sealed, back)
            restored.append(back)
        before = digest(folders, [folder / "memory" for folder in folders], entries, **settings)
        after = digest(folders, restored, entries, **settings)
    if before != after:
        raise Damaged("the restored agent did not do the same")
    return after


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--genesis", required=True, type=Path, help="champion/ of Aether_Genesis")
    parser.add_argument("--reverse", required=True, type=Path, help="champion/ of Aether_Reverse")
    parser.add_argument("--pack", required=True, type=Path)
    parser.add_argument("--budget", type=int, default=10**8)
    parser.add_argument("--goals", type=int, default=100)
    args = parser.parse_args()
    entries = [e for e in load(args.pack, "practice", uses=["practice"]).values()]
    found = rehearse((args.genesis, args.reverse), entries, budget=args.budget, goals=args.goals, questions=args.goals)
    print(f"restored and unchanged: {found}")


if __name__ == "__main__":
    main()
