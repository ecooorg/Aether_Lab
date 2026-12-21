"""Change journal of a JSON state folder: weekly snapshots plus one diff per change (Owner decision 2026-12-19).

For analysis the differences matter, not hundreds of full copies. The ACE state (``world_model.json``, about 13 MB,
and ``skills/*.json``) is rewritten by every experiment; ``data/ace-ledger`` keeps only the current state, and the
weekly squash of the history of ``data/`` drops Git's own deltas. This journal keeps every step instead:

    data/ace-history/
      diffs/<seq>-<run_id>.json.xz   what one experiment changed (set / del of JSON paths), seq from head.json
      snapshots/<seq>.json.xz        the whole state after <seq>; the first one, then the first change of each ISO week
      INDEX.tsv                      seq, run id, time, changed paths, diff bytes (xz)
      SNAPSHOTS.tsv                  seq and time of every snapshot

The state after any recorded seq is the newest snapshot at or before it plus the diffs after that snapshot
(``rebuild``). Paths are JSON lists: ``["world_model.json", "beliefs", "x", 3]``; the first element is the file.

    state_history.py record --before DIR --after DIR --history DIR --seq N --run-id ID
    state_history.py rebuild --history DIR --seq N --out DIR
"""

from __future__ import annotations

import argparse
import json
import lzma
import sys
from datetime import UTC, datetime
from pathlib import Path

FILES = ("world_model.json",)
DIRS = ("skills",)
DELETED = object()


def load_tree(folder: Path) -> dict:
    tree: dict = {}
    if not folder.is_dir():
        return tree
    for name in FILES:
        if (folder / name).is_file():
            tree[name] = json.loads((folder / name).read_text(encoding="utf-8"))
    for sub in DIRS:
        for path in sorted((folder / sub).glob("*.json")) if (folder / sub).is_dir() else []:
            tree[f"{sub}/{path.name}"] = json.loads(path.read_text(encoding="utf-8"))
    return tree


def _walk(value, path: list, out: dict) -> None:
    if isinstance(value, dict) and value:
        for key, item in value.items():
            _walk(item, path + [key], out)
    elif isinstance(value, list) and value:
        for index, item in enumerate(value):
            _walk(item, path + [index], out)
    else:
        out[json.dumps(path)] = value  # leaves, empty containers included


def _prefixes(value, path: list, out: set) -> None:
    out.add(json.dumps(path))
    if isinstance(value, dict):
        for key, item in value.items():
            _prefixes(item, path + [key], out)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            _prefixes(item, path + [index], out)


def diff(before: dict, after: dict) -> dict:
    """Leaf-level difference: ``set`` holds new or changed leaves, ``del`` the highest removed paths (JSON lists)."""
    old: dict = {}
    new: dict = {}
    _walk(before, [], old)
    _walk(after, [], new)
    sets = [[json.loads(k), v] for k, v in new.items() if k not in old or old[k] != v or type(old[k]) is not type(v)]
    present: set = set()
    _prefixes(after, [], present)
    dels: list = []
    seen: set = set()
    for key in old:
        if key in new:
            continue
        path = json.loads(key)
        for depth in range(1, len(path) + 1):
            prefix = json.dumps(path[:depth])
            if prefix not in present:
                if prefix not in seen:
                    seen.add(prefix)
                    dels.append(path[:depth])
                break
    return {"set": sets, "del": dels}


def _container(key):
    return [] if isinstance(key, int) else {}


def apply(tree: dict, patch: dict) -> dict:
    """Apply a ``diff`` result to a tree (in place, returned). Deletions run deepest first; emptied containers
    become empty leaves, which a later ``set`` of their own path records explicitly."""
    for path in sorted(patch.get("del", []), key=len, reverse=True):
        node = tree
        for key in path[:-1]:
            node = node[key]
        if isinstance(node, list):
            node[path[-1]] = DELETED
        else:
            node.pop(path[-1], None)
    _compact(tree)
    for path, value in patch.get("set", []):
        if not path:
            return value
        node = tree
        for key, nxt in zip(path[:-1], path[1:], strict=True):
            if isinstance(node, list):
                while len(node) <= key:
                    node.append(None)
                if not isinstance(node[key], (dict, list)):
                    node[key] = _container(nxt)
            elif key not in node or not isinstance(node[key], (dict, list)):
                node[key] = _container(nxt)
            node = node[key]
        last = path[-1]
        if isinstance(node, list):
            while len(node) <= last:
                node.append(None)
        node[last] = value
    return tree


def _compact(value):
    if isinstance(value, dict):
        for item in value.values():
            _compact(item)
    elif isinstance(value, list):
        value[:] = [item for item in value if item is not DELETED]
        for item in value:
            _compact(item)


def _write(path: Path, data) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    blob = lzma.compress(json.dumps(data, sort_keys=True, separators=(",", ":")).encode("utf-8"), preset=9)
    path.write_bytes(blob)
    return len(blob)


def _read(path: Path):
    return json.loads(lzma.decompress(path.read_bytes()))


def record(before: Path, after: Path, history: Path, seq: int, run_id: str, now: datetime | None = None) -> dict:
    now = now or datetime.now(UTC)
    old, new = load_tree(before), load_tree(after)
    snapshots = sorted((history / "snapshots").glob("*.json.xz")) if (history / "snapshots").is_dir() else []
    result = {"seq": seq, "run_id": run_id}
    if not snapshots:  # the journal starts with the state before this change
        _write(history / "snapshots" / f"{max(seq - 1, 0):06d}.json.xz", old)
    patch = diff(old, new)
    size = _write(history / "diffs" / f"{seq:06d}-{run_id}.json.xz", patch)
    result.update(changed=len(patch["set"]) + len(patch["del"]), diff_bytes=size)
    marks = history / "SNAPSHOTS.tsv"
    if not snapshots:
        with marks.open("a", encoding="utf-8") as out:
            out.write(f"{max(seq - 1, 0)}\t{now.isoformat()}\n")
    last_time = marks.read_text().splitlines()[-1].split("\t")[1] if marks.exists() else now.isoformat()
    if datetime.fromisoformat(last_time).isocalendar()[:2] != now.isocalendar()[:2]:
        result["snapshot_bytes"] = _write(history / "snapshots" / f"{seq:06d}.json.xz", new)
        with marks.open("a", encoding="utf-8") as out:
            out.write(f"{seq}\t{now.isoformat()}\n")
    with (history / "INDEX.tsv").open("a", encoding="utf-8") as out:
        out.write(f"{seq}\t{run_id}\t{now.isoformat()}\t{result['changed']}\t{size}\n")
    return result


def rebuild(history: Path, seq: int) -> dict:
    snapshots = sorted(int(p.name.split(".")[0]) for p in (history / "snapshots").glob("*.json.xz"))
    base = max((s for s in snapshots if s <= seq), default=None)
    if base is None:
        raise SystemExit(f"no snapshot at or before {seq}")
    tree = _read(history / "snapshots" / f"{base:06d}.json.xz")
    for path in sorted((history / "diffs").glob("*.json.xz")):
        step = int(path.name.split("-")[0])
        if base < step <= seq:
            tree = apply(tree, _read(path))
    return tree


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    rec = sub.add_parser("record")
    rec.add_argument("--before", type=Path, required=True)
    rec.add_argument("--after", type=Path, required=True)
    rec.add_argument("--history", type=Path, required=True)
    rec.add_argument("--seq", type=int, required=True)
    rec.add_argument("--run-id", required=True)
    reb = sub.add_parser("rebuild")
    reb.add_argument("--history", type=Path, required=True)
    reb.add_argument("--seq", type=int, required=True)
    reb.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "record":
        print(json.dumps(record(args.before, args.after, args.history, args.seq, args.run_id)))
        return 0
    tree = rebuild(args.history, args.seq)
    for name, value in tree.items():
        target = args.out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(value, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
