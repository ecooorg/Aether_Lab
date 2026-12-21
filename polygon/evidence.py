"""Lab evidence protocol (``lab-evidence@1``) and an append-only, hash-chained JSONL ledger.

One record per evaluated (or refused) submission. Records bind the task digest, the candidate digest, the submitting
project and commit, the generator, the evaluator version and the verdict. ``novel`` is true only for the first accepted
record of a candidate digest on a task: success of the lab counts novel accepted candidates, not replays
(owner decision 2026-12-14).
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from .self_improvement_outcomes import Outcome, classify_outcome

SCHEMA = "lab-evidence@1"
VERDICTS = ("accepted", "rejected", "refused", "failed")
REQUIRED = (
    "schema",
    "kind",
    "created_at",
    "task",
    "candidate",
    "project",
    "generator",
    "evaluator",
    "verdict",
    "reasons",
    "novel",
    "prev",
    "id",
)
GENESIS = "0" * 64


CLASSES = ("participant", "research", "control")


def record_class(record: dict[str, Any]) -> str:
    """participant | research | control. Records before 0.9.0 carry no class: it is derived the same way."""
    stored = record.get("class")
    if stored in CLASSES:
        return str(stored)
    if (record.get("generator") or {}).get("kind") == "reference":
        return "control"
    return "research" if record["project"]["id"] == "lab" else "participant"


def counts_as_novel(record: dict[str, Any]) -> bool:
    """Novelty as reported: a control is never novel, also when a record published before 0.9.0 says so."""
    return bool(record.get("novel")) and record_class(record) != "control"


class EvidenceError(ValueError):
    """A record or the ledger chain is invalid."""


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def record_id(body: dict[str, Any]) -> str:
    return hashlib.sha256(canonical({k: v for k, v in body.items() if k != "id"})).hexdigest()


def validate(record: dict[str, Any]) -> None:
    missing = [key for key in REQUIRED if key not in record]
    if missing:
        raise EvidenceError("missing: " + ", ".join(missing))
    if record["schema"] != SCHEMA or record["verdict"] not in VERDICTS:
        raise EvidenceError("bad schema or verdict")
    if record["novel"] and record["verdict"] != "accepted":
        raise EvidenceError("only an accepted record can be novel")
    if record["id"] != record_id(record):
        raise EvidenceError("id does not match the record body")
    decision = classify_outcome(
        record["verdict"],
        complete=record["verdict"] != "failed",
        identity_match=True,
        authorized=record["verdict"] != "refused",
        failures=record["reasons"],
    )
    expected = {
        "accepted": Outcome.PASSED,
        "rejected": Outcome.REJECTED,
        "refused": Outcome.BLOCKED,
        "failed": Outcome.INCONCLUSIVE,
    }[record["verdict"]]
    if decision.outcome is not expected:
        raise EvidenceError("verdict violates the shared fail-closed outcome contract")


class Ledger:
    def __init__(self, path: Path) -> None:
        self.path = path

    def records(self) -> Iterator[dict[str, Any]]:
        if not self.path.exists():
            return
        with self.path.open(encoding="utf-8") as handle:
            for line in handle:
                if line.strip():
                    yield json.loads(line)

    def verify(self) -> int:
        """Check every record and the hash chain; return the record count."""
        prev, count = GENESIS, 0
        for record in self.records():
            validate(record)
            if record["prev"] != prev:
                raise EvidenceError(f"chain broken at record {count}")
            prev, count = record["id"], count + 1
        return count

    def head(self) -> str:
        prev = GENESIS
        for record in self.records():
            prev = record["id"]
        return prev

    def accepted_digests(self, task_id: str) -> set[str]:
        return {
            r["candidate"]["sha256"]
            for r in self.records()
            if r["verdict"] == "accepted" and r["task"]["id"] == task_id
        }

    def accepted_structures(self, task_id: str, klass: str | None = None) -> set[str]:
        """Structural digests of accepted candidates (records before 0.7.0 have none: their sha256 stands in),
        optionally only of one record class."""
        return {
            r["candidate"].get("structure_sha256") or r["candidate"]["sha256"]
            for r in self.records()
            if r["verdict"] == "accepted" and r["task"]["id"] == task_id and (klass is None or record_class(r) == klass)
        }

    def is_novel(self, body: dict[str, Any]) -> bool:
        """Speed tasks: the first acceptance of a candidate structure within the record's class (participants are
        compared with participants, lab research generators with each other). Solve tasks: the first acceptance by the
        project. Controls (kind ``reference``) are never novel (audit 2026-12-14)."""
        if body["verdict"] != "accepted":
            return False
        klass = record_class(body)
        if klass == "control":
            return False
        task_id = body["task"]["id"]
        if body["task"].get("kind") == "solve":
            return not any(
                r["verdict"] == "accepted"
                and r["task"]["id"] == task_id
                and r["project"]["id"] == body["project"]["id"]
                for r in self.records()
            )
        structure = body["candidate"].get("structure_sha256") or body["candidate"]["sha256"]
        return structure not in self.accepted_structures(task_id, klass)

    def append(self, body: dict[str, Any]) -> dict[str, Any]:
        record = {
            "schema": SCHEMA,
            "created_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            **body,
            "prev": self.head(),
        }
        record["id"] = record_id(record)
        validate(record)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, sort_keys=True, allow_nan=False) + "\n")
        return record

    def summary(self) -> dict[str, Any]:
        """Per project and task: attempts, accepted, novel accepted, refused, failed."""
        table: dict[str, dict[str, dict[str, int]]] = {}
        for r in self.records():
            row = table.setdefault(r["project"]["id"], {}).setdefault(
                r["task"]["id"], {"attempts": 0, "accepted": 0, "novel": 0, "refused": 0, "failed": 0}
            )
            row["attempts"] += 1
            row["accepted"] += r["verdict"] == "accepted"
            row["novel"] += counts_as_novel(r)
            row["refused"] += r["verdict"] == "refused"
            row["failed"] += r["verdict"] == "failed"
        return table
