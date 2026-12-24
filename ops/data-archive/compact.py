"""Store repeating archive content once, without losing a byte (Owner decision 2026-12-24).

* ``artifacts/objects/<aa>/<sha>.delta``: a near-identical object kept as line differences against a full base object.
  ``<sha>`` is the SHA-256 of the original bytes; a base is always a full object (no chains).
* ``artifacts/manifest-days/<repo>/<workflow>/<YYYY-MM-DD>.jsonl``: the artifact manifests of one finished UTC day,
  one per line. The original ``<run_id>/<artifact>.json`` text is reproduced exactly.

Every replacement is verified before the original file is removed. Read an original with ``object_bytes`` /
``manifests``, or write the whole original layout back with ``restore``.

Usage: compact.py pack --root ROOT
       compact.py restore --root ROOT --out DIR
ROOT is a directory holding ``data/artifacts`` or ``artifacts`` (a checkout of Aether-data).
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path

DAYS = "manifest-days"
MAX_DELTA_RATIO = 0.4  # a delta must save more than this to be worth a second lookup
MAX_BASES = 8  # variants of one file that may each serve as a base
MIN_BYTES = 2048


def artifacts_dir(root: Path) -> Path:
    base = root / "data" / "artifacts"
    return base if base.is_dir() else root / "artifacts"


def render(manifest: dict) -> str:
    return json.dumps(manifest, indent=2, sort_keys=True) + "\n"


def day_rows(path: Path) -> dict[str, dict]:
    rows = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        rows[row["path"]] = row["manifest"]
    return rows


def manifests(base: Path):
    """Yield (path relative to ``base``, manifest) for loose and packed manifests."""
    for path in sorted(base.rglob("*.json")):
        relative = path.relative_to(base)
        if relative.parts[0] not in ("objects", DAYS) and path.name != "index.json":
            yield relative.as_posix(), json.loads(path.read_text(encoding="utf-8"))
    for path in sorted((base / DAYS).rglob("*.jsonl")):
        repo, workflow = path.relative_to(base / DAYS).parts[:2]
        for name, manifest in day_rows(path).items():
            yield f"{repo}/{workflow}/{name}", manifest


def object_path(base: Path, digest: str) -> Path:
    return base / "objects" / digest[:2] / digest


def delta_path(base: Path, digest: str) -> Path:
    return base / "objects" / digest[:2] / f"{digest}.delta"


def make_delta(source: bytes, target: bytes, base_digest: str) -> bytes:
    old, new = source.splitlines(keepends=True), target.splitlines(keepends=True)
    operations: list = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if tag == "equal":
            operations.append([i1, i2])
        elif j2 > j1:
            # latin-1 maps every byte to one character, so any content survives the JSON round trip
            operations.append(b"".join(new[j1:j2]).decode("latin-1"))
    return (json.dumps({"base": base_digest, "ops": operations}, separators=(",", ":")) + "\n").encode()


def apply_delta(source: bytes, delta: bytes) -> bytes:
    lines = source.splitlines(keepends=True)
    return b"".join(
        op.encode("latin-1") if isinstance(op, str) else b"".join(lines[op[0] : op[1]])
        for op in json.loads(delta)["ops"]
    )


def delta_base(base: Path, digest: str) -> str:
    return json.loads(delta_path(base, digest).read_bytes())["base"]


def from_delta(base: Path, digest: str) -> bytes:
    delta = delta_path(base, digest).read_bytes()
    return apply_delta(object_path(base, json.loads(delta)["base"]).read_bytes(), delta)


def object_bytes(base: Path, digest: str) -> bytes:
    """Original bytes of a stored object, full or delta; fails when they do not match the SHA-256."""
    full = object_path(base, digest)
    data = full.read_bytes() if full.is_file() else from_delta(base, digest)
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"object does not match its SHA-256: {digest}")
    return data


def pack_objects(base: Path, today: str) -> dict:
    groups: dict[tuple, dict[str, str]] = {}
    for path, manifest in manifests(base):
        repo, workflow = path.split("/")[:2]
        day = str(manifest.get("created_at", ""))[:10]
        for name, entry in manifest.get("files", {}).items():
            digest = entry.get("sha256")
            if digest and day < today:
                groups.setdefault((repo, workflow, name), {}).setdefault(digest, day)
    used = {delta_base(base, p.name[:64]) for p in (base / "objects").rglob("*.delta")}
    packed = saved = 0
    for key in sorted(groups):
        members = sorted(groups[key], key=lambda d: (groups[key][d], d))
        bases = [d for d in members if d in used][:MAX_BASES]
        for digest in members:
            full = object_path(base, digest)
            if digest in used or not full.is_file():
                continue
            if delta_path(base, digest).is_file():  # stored again after packing: the delta already covers it
                if from_delta(base, digest) == full.read_bytes():
                    full.unlink()
                continue
            data = full.read_bytes()
            if len(data) < MIN_BYTES or hashlib.sha256(data).hexdigest() != digest:
                continue
            best = None
            for candidate in reversed(bases):
                source = object_path(base, candidate).read_bytes()
                delta = make_delta(source, data, candidate)
                if len(delta) <= len(data) * MAX_DELTA_RATIO and apply_delta(source, delta) == data:
                    best = delta
                    used.add(candidate)
                    break
            if best is None:
                if len(bases) < MAX_BASES:
                    bases.append(digest)
                    used.add(digest)
                continue
            delta_path(base, digest).write_bytes(best)
            if from_delta(base, digest) != data:
                delta_path(base, digest).unlink()
                raise ValueError(f"delta does not reproduce {digest}")
            full.unlink()
            packed += 1
            saved += len(data) - len(best)
    return {"objects_packed": packed, "object_bytes_saved": saved}


def pack_manifests(base: Path, today: str) -> dict:
    days: dict[Path, list[Path]] = {}
    for path in sorted(base.rglob("*.json")):
        relative = path.relative_to(base)
        if len(relative.parts) != 4 or relative.parts[0] in ("objects", DAYS):
            continue
        text = path.read_text(encoding="utf-8")
        manifest = json.loads(text)
        day = str(manifest.get("created_at", ""))[:10]
        if not day or day >= today or render(manifest) != text:
            continue  # unfinished day, or a text this format could not reproduce: stays as it is
        repo, workflow = relative.parts[:2]
        days.setdefault(base / DAYS / repo / workflow / f"{day}.jsonl", []).append(path)
    count = 0
    for target, paths in days.items():
        rows = day_rows(target) if target.is_file() else {}
        originals = {f"{p.parent.name}/{p.name}": p.read_text(encoding="utf-8") for p in paths}
        rows.update({name: json.loads(text) for name, text in originals.items()})
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            "".join(
                json.dumps({"path": n, "manifest": rows[n]}, sort_keys=True, separators=(",", ":")) + "\n"
                for n in sorted(rows)
            ),
            encoding="utf-8",
        )
        written = day_rows(target)
        for path in paths:
            name = f"{path.parent.name}/{path.name}"
            if render(written[name]) != originals[name]:
                raise ValueError(f"packed manifest does not reproduce {path}")
            path.unlink()
            count += 1
            if not any(path.parent.iterdir()):
                path.parent.rmdir()
    return {"manifests_packed": count, "day_files_written": len(days)}


def pack(root: Path, today: str | None = None) -> dict:
    base = artifacts_dir(root)
    if not base.is_dir():
        return {"objects_packed": 0, "manifests_packed": 0}
    today = today or datetime.now(UTC).strftime("%Y-%m-%d")
    return {**pack_objects(base, today), **pack_manifests(base, today)}


def restore(root: Path, out: Path) -> dict:
    """Write every manifest and stored object in the original layout under ``out``."""
    base = artifacts_dir(root)
    count = 0
    for path, manifest in manifests(base):
        target = out / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render(manifest), encoding="utf-8")
        count += 1
    digests = {p.name[:64] for p in (base / "objects").rglob("*") if p.is_file()}
    for digest in digests:
        target = object_path(out, digest)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(object_bytes(base, digest))
    return {"manifests": count, "objects": len(digests)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("pack", "restore"))
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    if args.command == "restore":
        if args.out is None:
            parser.error("restore needs --out")
        print(json.dumps(restore(args.root, args.out), sort_keys=True))
    else:
        print(json.dumps(pack(args.root), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
