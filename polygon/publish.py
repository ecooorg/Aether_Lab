"""Merge freshly evaluated records into the published ledger. Runs in a job that never executes candidate code.

The evaluation job writes its records to a fresh ledger of its own. This step verifies that ledger, then re-appends
each record body to the published ledger: the chain link, the id and ``novel`` are recomputed against the published
state, so concurrent evaluations never fork the chain and novelty is decided once, in order of publication. The
published ledger is never rewritten: the result must start with its exact bytes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

from .evidence import EvidenceError, Ledger, record_id

RECOMPUTED = ("prev", "id", "novel")


def merge(published: Path, fresh: Path, out: Path) -> int:
    Ledger(fresh).verify()
    if published.exists():
        Ledger(published).verify()
        shutil.copyfile(published, out)
    else:
        out.write_text("", encoding="utf-8")
    target = Ledger(out)
    added = 0
    for record in Ledger(fresh).records():
        body = {k: v for k, v in record.items() if k not in RECOMPUTED + ("schema",)}
        body["novel"] = target.is_novel(body)
        created = body.pop("created_at")
        appended = target.append(body)
        if appended["created_at"] != created:  # keep the evaluation time, not the publication time
            appended = _restamp(target, created)
        added += 1
    old = published.read_bytes() if published.exists() else b""
    if not out.read_bytes().startswith(old):
        raise EvidenceError("merged ledger does not extend the published ledger")
    target.verify()
    return added


def _restamp(ledger: Ledger, created: str) -> dict[str, object]:
    """Rewrite only the last line (just appended here) with the original evaluation time."""
    lines = ledger.path.read_text(encoding="utf-8").splitlines(keepends=True)
    record = json.loads(lines[-1])
    record["created_at"] = created
    record["id"] = record_id(record)
    lines[-1] = json.dumps(record, sort_keys=True, allow_nan=False) + "\n"
    ledger.path.write_text("".join(lines), encoding="utf-8")
    return record


def store_sources(ledger: Path, sources: Path, candidates: Path) -> int:
    """Copy the source of every accepted record whose text matches its digest into ``candidates/TASK/SHA.py``."""
    stored = 0
    for record in Ledger(ledger).records():
        if record["verdict"] != "accepted":
            continue
        task_id, digest = record["task"]["id"], record["candidate"]["sha256"]
        source = sources / task_id / f"{digest}.py"
        target = candidates / task_id / f"{digest}.py"
        if target.exists():
            if hashlib.sha256(target.read_bytes()).hexdigest() == digest:
                continue
            print(f"warning: stored source {target} does not match its digest; replacing it", file=sys.stderr)
        if not source.is_file():
            continue
        data = source.read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        stored += 1
    return stored


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--published", type=Path, required=True)
    parser.add_argument("--fresh", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--sources", type=Path, default=None)
    parser.add_argument("--candidates", type=Path, default=Path("candidates"))
    args = parser.parse_args(argv)
    try:
        added = merge(args.published, args.fresh, args.out)
    except (EvidenceError, ValueError, KeyError) as error:
        print(f"refused: {error}", file=sys.stderr)
        return 1
    stored = store_sources(args.out, args.sources, args.candidates) if args.sources else 0
    print(f"{added} records published, {stored} sources stored")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
