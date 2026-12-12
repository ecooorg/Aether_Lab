"""Append-only, hash-chained experience ledger plus the trusted application of validated experiment deltas.

Layout under the ledger root (the ``ace-ledger`` branch)::

    head.json                  {"seq": n, "hash": "..."}
    entries/<seq>-<run>.json   one hash-chained entry per accepted experiment
    skills/<id>.json           verified skills (replaced only by a higher version)
    world_model.json           current world model (history may only be extended)
    snapshots/                 compacted older entries (see snapshots.py)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ace.skill_library import Skill, SkillRegistry, reverify, validate_skill
from ace.verification.acceptance import AcceptancePolicy

from .serialization import digest, pretty, read_json, require_valid, validate

GENESIS = "0"
TRUSTED_POLICY = AcceptancePolicy()  # a delta may never be accepted under a weaker policy


class LedgerError(ValueError):
    pass


def entry_hash(entry: dict[str, Any]) -> str:
    return digest({key: value for key, value in entry.items() if key != "hash"})


@dataclass
class Ledger:
    root: Path
    _entries: list[dict[str, Any]] = field(default_factory=list)

    # ---- reading -----------------------------------------------------------------------------------
    def entries(self) -> list[dict[str, Any]]:
        from .snapshots import snapshot_entries

        found = list(snapshot_entries(self.root))
        directory = self.root / "entries"
        if directory.is_dir():
            for path in sorted(directory.glob("*.json")):
                found.append(read_json(path))
        found.sort(key=lambda item: item["seq"])
        return found

    def head(self) -> dict[str, Any]:
        entries = self.entries()
        return {"seq": entries[-1]["seq"], "hash": entries[-1]["hash"]} if entries else {"seq": 0, "hash": GENESIS}

    def verify_chain(self) -> list[str]:
        """Problems in the chain: schema errors, a broken link, a wrong hash, a gap in the sequence, a stale head."""
        problems: list[str] = []
        previous, expected = GENESIS, 1
        for item in self.entries():
            for problem in validate("ledger_entry", item):
                problems.append(f"entry {item.get('seq')}: {problem}")
            if item.get("seq") != expected:
                problems.append(f"entry {item.get('seq')}: sequence gap, expected {expected}")
            if item.get("prev_hash") != previous:
                problems.append(f"entry {item.get('seq')}: broken link")
            if item.get("hash") != entry_hash(item):
                problems.append(f"entry {item.get('seq')}: hash mismatch")
            previous, expected = item.get("hash", ""), expected + 1
        head_path = self.root / "head.json"
        if head_path.is_file() and read_json(head_path) != self.head():
            problems.append("head.json does not match the chain")
        return problems

    # ---- writing -----------------------------------------------------------------------------------
    def append(self, run_id: str, kind: str, payload: dict[str, Any]) -> dict[str, Any]:
        head = self.head()
        entry = {"schema": "ace-ledger-entry@1", "seq": head["seq"] + 1, "prev_hash": head["hash"], "run_id": run_id,
                 "kind": kind, "recorded_at": datetime.now(timezone.utc).isoformat(), "payload": payload}
        entry["hash"] = entry_hash(entry)
        require_valid("ledger_entry", entry)
        directory = self.root / "entries"
        directory.mkdir(parents=True, exist_ok=True)
        (directory / f"{entry['seq']:06d}-{run_id}.json").write_text(pretty(entry), encoding="utf-8")
        (self.root / "head.json").write_text(pretty({"seq": entry["seq"], "hash": entry["hash"]}), encoding="utf-8")
        return entry

    def load_registry(self) -> SkillRegistry:
        return SkillRegistry.load(self.root)

    def load_world_model(self) -> dict[str, Any] | None:
        path = self.root / "world_model.json"
        return read_json(path) if path.is_file() else None


def _weaker(policy: dict[str, Any]) -> list[str]:
    floor = TRUSTED_POLICY.to_dict()
    reasons = []
    for key in ("min_holdout_size", "min_holdout_accuracy", "search_count"):
        if policy.get(key, 0) < floor[key]:
            reasons.append(f"policy {key} is weaker than the trusted minimum")
    if policy.get("max_open_counterexamples", 99) > floor["max_open_counterexamples"]:
        reasons.append("policy allows open counterexamples")
    if policy.get("max_steps", 10**9) > floor["max_steps"]:
        reasons.append("policy allows a higher step cost than the trusted maximum")
    return reasons


_DELTA_FILES = {"record.json", "skills", "world_model.json", "report.json"}


def dependency_order(files: list[Path]) -> list[Path]:
    """Skill files in an order where every skill comes after the skills of the same delta it calls.

    A skill may call another skill learned later in the same run (observed: ``g24_3`` calls ``g24_4``); sorting by name
    re-verified the caller first and refused the whole delta. Dependencies that are neither in the ledger nor in the delta
    keep their file in the order, so re-verification still refuses them; a cycle is refused here.
    """
    pending = {path.stem: (path, set(Skill.from_dict(read_json(path)).depends_on)) for path in files}
    ordered: list[Path] = []
    while pending:
        ready = sorted(name for name, (_, deps) in pending.items() if not deps & set(pending))
        if not ready:
            raise LedgerError("skills of this delta call each other in a cycle: " + ", ".join(sorted(pending)[:5]))
        for name in ready:
            ordered.append(pending.pop(name)[0])
    return ordered


def apply_delta(ledger: Ledger, delta: Path, run_id: str) -> dict[str, Any]:
    """Validate an experiment delta independently and, only if everything holds, add it to the ledger.

    Nothing the experiment claims is trusted: every skill is re-verified here with the trusted policy, the
    record is checked against the files, and the world-model history may only be extended. Raises LedgerError
    and leaves the ledger untouched on any failure.
    """
    problems = ledger.verify_chain()
    if problems:
        raise LedgerError("ledger chain is invalid: " + "; ".join(problems[:3]))
    record = read_json(delta / "record.json")
    bad = validate("experiment_record", record)
    if bad:
        raise LedgerError("record invalid: " + "; ".join(bad[:3]))
    if record["run_id"] != run_id:
        raise LedgerError("record run_id does not match the run being finalized")
    extra = sorted(item.name for item in delta.iterdir() if item.name not in _DELTA_FILES)
    if extra:
        raise LedgerError("unexpected files in the delta: " + ", ".join(extra[:5]))
    if any(entry["run_id"] == run_id for entry in ledger.entries()):
        raise LedgerError("this run was already finalized")
    if record["input_head"] != ledger.head():
        raise LedgerError("the ledger changed since the experiment started; run it again")
    weaker = _weaker(record["policy"])
    if weaker:
        raise LedgerError("; ".join(weaker))

    registry = ledger.load_registry()
    staged = SkillRegistry()
    staged.skills = dict(registry.skills)
    declared = {item["skill_id"]: item["digest"] for item in record["skills"]}
    files = sorted((delta / "skills").glob("*.json")) if (delta / "skills").is_dir() else []
    if {path.stem for path in files} != set(declared):
        raise LedgerError("skill files do not match the record")
    for path in dependency_order(files):
        data = read_json(path)
        bad = validate("skill", data)
        if bad:
            raise LedgerError(f"skill {path.stem} invalid: " + "; ".join(bad[:3]))
        skill = Skill.from_dict(data)
        if skill.skill_id != path.stem or skill.digest() != declared[skill.skill_id]:
            raise LedgerError(f"skill {path.stem} does not match its declared digest")
        library = {key: value for key, value in staged.library().items()}
        errors = validate_skill(skill, library)
        if errors:
            raise LedgerError(f"skill {skill.skill_id}: " + "; ".join(errors[:3]))
        decision = reverify(skill, TRUSTED_POLICY, library)
        if not decision.accepted:
            raise LedgerError(f"skill {skill.skill_id} failed independent re-verification: " + "; ".join(decision.reasons))
        staged.register(skill, decision)

    world = read_json(delta / "world_model.json")
    bad = validate("world_model", world)
    if bad:
        raise LedgerError("world model invalid: " + "; ".join(bad[:3]))
    previous = ledger.load_world_model()
    if previous is not None:
        old_records = previous["transitions"]["records"]
        if world["transitions"]["records"][: len(old_records)] != old_records:
            raise LedgerError("world model history was rewritten")
        for key, cells in previous["transitions"]["counts"].items():
            for action, values in cells.items():
                now = world["transitions"]["counts"].get(key, {}).get(action)
                if now is None or now[0] < values[0] or now[1] < values[1]:
                    raise LedgerError("transition counts decreased")

    # everything verified: write
    staged.save(ledger.root)
    (ledger.root / "world_model.json").write_text(pretty(world), encoding="utf-8")
    entry = ledger.append(run_id, "experiment", {
        "config_digest": record["config_digest"], "seed": record["seed"], "code_sha": record["code_sha"],
        "result_digest": record["result_digest"], "skills": record["skills"], "actions": record["actions"],
        "calibration": record["calibration"]})
    return entry
