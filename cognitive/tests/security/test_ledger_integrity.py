import json
import shutil
from pathlib import Path

import pytest

from ace.memory import Ledger
from ace.memory.ledger import LedgerError, apply_delta

STATE_EXAMPLE = Path(__file__).resolve().parents[2] / "state/examples/ledger"


def test_a_tampered_skill_is_refused(fresh):
    ledger, delta = fresh
    path = delta / "skills" / "sorted_unique.json"
    data = json.loads(path.read_text())
    data["program"] = "(sort x)"  # claims the original evidence for a weaker program
    path.write_text(json.dumps(data))
    with pytest.raises(LedgerError):
        apply_delta(ledger, delta, "1001")
    assert ledger.verify_chain() == [] and ledger.head()["seq"] == 0


def test_forged_evidence_is_refused(fresh):
    ledger, delta = fresh
    path = delta / "skills" / "sum_even.json"
    data = json.loads(path.read_text())
    data["program"] = "(sum x)"
    data["evidence"]["holdout_accuracy"] = 1.0
    path.write_text(json.dumps(data))
    with pytest.raises(LedgerError):
        apply_delta(ledger, delta, "1001")


def test_a_weaker_policy_than_the_trusted_one_is_refused(fresh):
    ledger, delta = fresh
    record = json.loads((delta / "record.json").read_text())
    record["policy"]["min_holdout_size"] = 5
    (delta / "record.json").write_text(json.dumps(record))
    with pytest.raises(LedgerError):
        apply_delta(ledger, delta, "1001")


def test_run_id_must_match_and_must_be_new(fresh):
    ledger, delta = fresh
    with pytest.raises(LedgerError):
        apply_delta(ledger, delta, "other")
    apply_delta(ledger, delta, "1001")
    with pytest.raises(LedgerError):
        apply_delta(ledger, delta, "1001")  # idempotent: no second entry for the same run


def test_a_stale_delta_cannot_be_applied_to_a_moved_ledger(fresh):
    ledger, delta = fresh
    ledger.append("77", "experiment", {})
    with pytest.raises(LedgerError):
        apply_delta(ledger, delta, "1001")


def test_world_model_may_not_forget_history(fresh):
    ledger, delta = fresh
    apply_delta(ledger, delta, "1001")
    next_dir = delta.parent / "next"
    shutil.copytree(delta, next_dir)
    record = json.loads((next_dir / "record.json").read_text())
    record["input_head"] = ledger.head()
    record["skills"] = []
    (next_dir / "record.json").write_text(json.dumps(record))
    model = json.loads((next_dir / "world_model.json").read_text())
    model["transitions"]["records"] = []
    (next_dir / "world_model.json").write_text(json.dumps(model))
    with pytest.raises(LedgerError):
        apply_delta(ledger, next_dir, "1001")


@pytest.mark.parametrize("name", ["../evil", "a/b", "a\\b", "", "A", "x" * 80, "..", "con\x00"])
def test_skill_ids_cannot_escape_the_ledger_directory(fresh, name):
    ledger, delta = fresh
    path = delta / "skills" / "sum_even.json"
    data = json.loads(path.read_text())
    data["skill_id"] = name
    path.write_text(json.dumps(data))
    with pytest.raises(Exception):  # noqa: B017 - any refusal is acceptable, writing is not
        apply_delta(ledger, delta, "1001")
    assert not any(p.name == "evil.json" for p in ledger.root.parent.rglob("*.json"))


def test_unexpected_files_in_a_delta_are_refused(fresh):
    ledger, delta = fresh
    (delta / "run.sh").write_text("echo hi")
    with pytest.raises(LedgerError):
        apply_delta(ledger, delta, "1001")


def test_example_state_in_the_repository_is_a_valid_chain():
    assert Ledger(STATE_EXAMPLE).verify_chain() == []
