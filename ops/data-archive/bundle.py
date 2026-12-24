"""Keep each finished day of the archive as one compressed file in main (Owner decision 2026-12-24).

Loose files of a finished UTC day become ``days/<YYYY-MM-DD>.tar.xz``: artifact manifests, the artifact files they
name (full bytes, so a day is self-contained) and the workflow logs of that day, all under their original paths.
Branch snapshot folders become ``branches/<repo>/<name>.tar.xz``. Today's files and the log indexes stay loose.
Nothing leaves GitHub; originals are removed only after the written bundle is read back and compared byte for byte.
Read a day with ``tar -xJf days/<day>.tar.xz``.

Usage: bundle.py --root ROOT   (ROOT holds ``data/`` or is a checkout of Aether-data)
"""

from __future__ import annotations

import argparse
import io
import json
import lzma
import re
import shutil
import tarfile
from datetime import UTC, datetime
from pathlib import Path

import compact

DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def read_bundle(path: Path) -> dict[str, bytes]:
    if not path.is_file():
        return {}
    with tarfile.open(path, "r:xz") as tar:
        return {member.name: tar.extractfile(member).read() for member in tar.getmembers() if member.isfile()}


def write_bundle(path: Path, members: dict[str, bytes]) -> None:
    """Deterministic tar.xz (same content gives the same bytes), verified by reading it back."""
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w", format=tarfile.GNU_FORMAT) as tar:
        # members keep the order they were added in; the solid stream shares what near-identical files repeat
        for name, data in members.items():
            info = tarfile.TarInfo(name)
            info.size, info.mtime, info.mode = len(data), 0, 0o644
            tar.addfile(info, io.BytesIO(data))
    path.parent.mkdir(parents=True, exist_ok=True)
    fresh = path.with_name(path.name + ".new")
    fresh.write_bytes(lzma.compress(raw.getvalue(), preset=6))
    if read_bundle(fresh) != members:
        raise ValueError(f"bundle does not reproduce its members: {path}")
    fresh.replace(path)


def remove_empty(folder: Path) -> None:
    for sub in sorted(folder.rglob("*"), reverse=True):
        if sub.is_dir() and not any(sub.iterdir()):
            sub.rmdir()


def bundle_days(root: Path, today: str) -> dict:
    data = root / "data" if (root / "data").is_dir() else root
    base = data / "artifacts"
    days: dict[str, dict[str, object]] = {}
    kept: set[str] = set()  # objects still named by loose manifests of unfinished days
    for name, manifest in compact.manifests(base) if base.is_dir() else []:
        day = str(manifest.get("created_at", ""))[:10]
        digests = [e["sha256"] for e in manifest.get("files", {}).values() if e.get("sha256")]
        if DAY.match(day) and day < today:
            found = days.setdefault(day, {"manifests": {}, "objects": [], "logs": []})
            found["manifests"][name] = manifest
            found["objects"] += digests
        else:
            kept.update(digests)
    for log in sorted((data / "logs").glob("*/workflow-logs/*/*/*")):
        day = log.parent.name
        if log.is_file() and DAY.match(day) and day < today:
            days.setdefault(day, {"manifests": {}, "objects": [], "logs": []})["logs"].append(log)

    packed: set[str] = set()
    files = 0
    for day, found in sorted(days.items()):
        target = data / "days" / f"{day}.tar.xz"
        members = read_bundle(target)
        fresh: dict[str, bytes] = {}
        for name, manifest in sorted(found["manifests"].items()):
            fresh[f"artifacts/{name}"] = compact.render(manifest).encode()
        for digest in dict.fromkeys(found["objects"]):
            if compact.object_path(base, digest).is_file() or compact.delta_path(base, digest).is_file():
                fresh[f"artifacts/objects/{digest[:2]}/{digest}"] = compact.object_bytes(base, digest)
                packed.add(digest)
        for log in found["logs"]:
            fresh[log.relative_to(data).as_posix()] = log.read_bytes()
        if fresh:
            members.update(fresh)
            write_bundle(target, members)
            files += 1

    for found in days.values():
        for log in found["logs"]:
            log.unlink()
        for name in found["manifests"]:
            loose = base / name
            if loose.is_file():
                loose.unlink()
    for path in sorted((base / compact.DAYS).rglob("*.jsonl")):
        if path.stem < today:
            path.unlink()
    bases_kept = {
        compact.delta_base(base, digest) for digest in kept if compact.delta_path(base, digest).is_file()
    }
    for digest in packed - kept:
        compact.delta_path(base, digest).unlink(missing_ok=True)
        if digest not in bases_kept:
            compact.object_path(base, digest).unlink(missing_ok=True)
    for folder in (base, data / "logs"):
        if folder.is_dir():
            remove_empty(folder)
    return {"day_bundles_written": files}


def bundle_branches(root: Path) -> dict:
    data = root / "data" if (root / "data").is_dir() else root
    count = 0
    for folder in sorted((data / "branches").glob("*/*")):
        if not folder.is_dir():
            continue
        if any(p.is_symlink() for p in folder.rglob("*")):
            continue  # a link cannot be compared byte for byte: the snapshot stays as files
        members = {p.relative_to(folder).as_posix(): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}
        write_bundle(folder.with_name(folder.name + ".tar.xz"), members)
        shutil.rmtree(folder)
        count += 1
    return {"branch_bundles_written": count}


def bundle(root: Path, today: str | None = None) -> dict:
    today = today or datetime.now(UTC).strftime("%Y-%m-%d")
    return {**bundle_days(root, today), **bundle_branches(root)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=Path("."))
    print(json.dumps(bundle(parser.parse_args(argv).root), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
