"""Folders of the private ecooorg/Aether-data as the lab data stores (owner decision 2026-12-21).

Every store is a folder ``lab/<name>/`` of Aether-data's ``main``. Workflows use the store in a get / change / put loop:

    python ops/store.py get lab-ledger ledger            # files of lab/lab-ledger into ./ledger (plus .store-base)
    ... change ./ledger ...
    python ops/store.py put lab-ledger ledger "message"  # exit 0 pushed, 3 conflict: the store changed meanwhile

``put`` never overwrites a store that changed after ``get`` (exit 3: get again and redo the change); a ``main`` that
moved for other reasons is fetched again and the push repeated. Only the store's folder is checked out (sparse,
blobless, depth 1). Pushes use ``ECOOORG_DATA_TOKEN`` (else ``GH_TOKEN``); Aether-data runs no workflows, so no commit
message needs ``[skip ci]``.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

BASE = ".store-base"
PREFIX = "lab"  # folder of the store inside the data repository (lab/<name>)
DATA_REPOSITORY = "ecooorg/Aether-data"
CONFLICT = 3
DATA_LIMIT_BYTES = 1024 * 1024 * 1024
FILE_LIMIT_BYTES = 50 * 1024 * 1024  # one file, any store


def git(args: list[str], cwd: Path | None = None, check: bool = True) -> str:
    done = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=False)
    if check and done.returncode != 0:
        raise RuntimeError(f"git {' '.join(args[:3])}: {done.stderr.strip()[-400:]}")
    return done.stdout.strip()


def remote_url() -> str:
    if os.environ.get("STORE_REMOTE"):  # tests: a local bare repository
        return os.environ["STORE_REMOTE"]
    repo = os.environ.get("STORE_REPOSITORY") or DATA_REPOSITORY
    token = os.environ.get("ECOOORG_DATA_TOKEN") or os.environ.get("GH_TOKEN", "")
    auth = f"x-access-token:{token}@" if token else ""
    return f"https://{auth}github.com/{repo}.git"


def checkout(name: str, where: Path) -> str:
    """Sparse, blobless clone of main holding only lab/<name>; returns the tree id of the store ('' if absent)."""
    git(["clone", "-q", "--depth", "1", "--filter=blob:none", "--sparse", "--branch", "main", remote_url(), str(where)])
    git(["sparse-checkout", "set", "--no-cone", f"/{PREFIX}/{name}/"], cwd=where)
    return git(["rev-parse", f"HEAD:{PREFIX}/{name}"], cwd=where, check=False)


def get(name: str, target: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp) / "repo"
        tree = checkout(name, repo)
        if target.exists():
            shutil.rmtree(target)
        source = repo / PREFIX / name
        if source.is_dir():
            shutil.copytree(source, target)
        else:
            target.mkdir(parents=True)
        (target / BASE).write_text(tree + "\n")



def projected_data_bytes(name: str, replacement: Path) -> int:
    """Project full Aether-data source-tree bytes after replacing one lab store."""
    token = os.environ.get("ECOOORG_DATA_TOKEN") or os.environ.get("GH_TOKEN", "")
    if not token:
        raise RuntimeError("Aether-data size guard requires ECOOORG_DATA_TOKEN or GH_TOKEN")
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    def read(url: str) -> dict:
        request = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)
    meta = read(f"https://api.github.com/repos/{DATA_REPOSITORY}")
    branch = read(f"https://api.github.com/repos/{DATA_REPOSITORY}/branches/{meta['default_branch']}")
    sha = branch["commit"]["sha"]
    tree = read(f"https://api.github.com/repos/{DATA_REPOSITORY}/git/trees/{sha}?recursive=1")
    if tree.get("truncated"):
        raise RuntimeError("Aether-data tree was truncated; refusing an unverifiable write")
    prefix = f"{PREFIX}/{name}/"
    total = sum(int(row.get("size", 0)) for row in tree.get("tree", []) if row.get("type") == "blob")
    previous = sum(int(row.get("size", 0)) for row in tree.get("tree", [])
                   if row.get("type") == "blob" and row.get("path", "").startswith(prefix))
    sizes = {path: path.stat().st_size for path in replacement.rglob("*") if path.is_file()}
    for path, size in sizes.items():
        if size > FILE_LIMIT_BYTES:
            mib = size / (1024 * 1024)
            raise RuntimeError(f"{path.name}: {mib:.1f} MiB, a file may be 50 MiB. No commit was created.")
    replacement_bytes = sum(sizes.values())
    projected = total - previous + replacement_bytes
    if projected > DATA_LIMIT_BYTES:
        raise RuntimeError(
            f"Aether-data source payload would be {projected / (1024 * 1024):.2f} MiB; "
            f"hard limit is 1024 MiB. No commit was created."
        )
    return projected

def put(name: str, source: Path, message: str, attempts: int = 6) -> int:
    base = (source / BASE).read_text().strip() if (source / BASE).exists() else ""
    for attempt in range(1, attempts + 1):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            tree = checkout(name, repo)
            if tree != base:
                print(f"store {name}: changed since get ({base[:12] or 'absent'} -> {tree[:12] or 'absent'})")
                return CONFLICT
            folder = repo / PREFIX / name
            if folder.exists():
                shutil.rmtree(folder)
            shutil.copytree(source, folder, ignore=shutil.ignore_patterns(BASE, ".git"))
            projected = projected_data_bytes(name, folder)
            print(f"Aether-data projected source payload: {projected / (1024 * 1024):.2f} MiB / 1024 MiB")
            git(["add", "-A", "--sparse", f"{PREFIX}/{name}"], cwd=repo)
            if not git(["status", "--porcelain"], cwd=repo):
                print(f"store {name}: nothing to commit")
                return 0
            git(
                [
                    "-c",
                    "user.name=aether-lab",
                    "-c",
                    "user.email=aether-lab@users.noreply.github.com",
                    "commit",
                    "-q",
                    "-m",
                    message,
                ],
                cwd=repo,
            )
            pushed = subprocess.run(
                ["git", "push", "-q", "origin", "HEAD:refs/heads/main"],
                cwd=repo,
                capture_output=True,
                text=True,
                check=False,
            )
            if pushed.returncode == 0:
                (source / BASE).write_text(git(["rev-parse", f"HEAD:{PREFIX}/{name}"], cwd=repo) + "\n")
                print(f"store {name}: pushed {git(['rev-parse', '--short', 'HEAD'], cwd=repo)}")
                return 0
            print(f"store {name}: push attempt {attempt} rejected; main moved, retrying")
        time.sleep(3 * attempt)
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    g = sub.add_parser("get")
    g.add_argument("name")
    g.add_argument("target", type=Path)
    p = sub.add_parser("put")
    p.add_argument("name")
    p.add_argument("source", type=Path)
    p.add_argument("message")
    args = parser.parse_args(argv)
    if ".." in args.name or args.name.startswith("/"):
        raise SystemExit("bad store name")
    if args.command == "get":
        get(args.name, args.target)
        return 0
    return put(args.name, args.source, args.message)


if __name__ == "__main__":
    sys.exit(main())
