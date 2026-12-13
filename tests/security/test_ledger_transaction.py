import json
import os
from pathlib import Path

import pytest

from ace.memory import transaction as tx
from ace.memory.ledger import LedgerError, apply_delta
from ace.memory.transaction import Transaction, TransactionError


class Crash(RuntimeError):
    """Stands in for a killed process: the exception leaves the files exactly as a kill would."""


def snapshot(root: Path) -> dict[str, str]:
    return {str(path.relative_to(root)): path.read_text(encoding="utf-8") for path in sorted(root.rglob("*")) if path.is_file()}


def crash_on_nth_replace(monkeypatch, n):
    real, calls = os.replace, {"count": 0}

    def replace(src, dst, *args, **kwargs):
        calls["count"] += 1
        if calls["count"] == n:
            raise Crash("simulated kill")
        return real(src, dst, *args, **kwargs)

    monkeypatch.setattr(tx.os, "replace", replace)


def test_a_crash_before_the_commit_point_leaves_the_ledger_untouched(fresh, monkeypatch):
    ledger, delta = fresh
    before = snapshot(ledger.root)
    crash_on_nth_replace(monkeypatch, 1)  # the manifest rename: the commit point itself fails
    with pytest.raises(Crash):
        apply_delta(ledger, delta, "1001")
    assert snapshot(ledger.root) == before and ledger.verify_chain() == []


def test_a_kill_during_staging_is_rolled_back_by_recovery(fresh):
    ledger, delta = fresh
    before = snapshot(ledger.root)
    (ledger.root / ".tx" / "files" / "skills").mkdir(parents=True)
    (ledger.root / ".tx" / "files" / "skills" / "half.json").write_text("{")  # staged, no manifest yet
    assert any("unfinished" in problem for problem in ledger.verify_chain())
    assert ledger.recover() == "rolled_back"
    assert snapshot(ledger.root) == before
    apply_delta(ledger, delta, "1001")
    assert ledger.verify_chain() == [] and ledger.head()["seq"] == 1


@pytest.mark.parametrize("n", [2, 3, 4, 5])
def test_a_crash_while_switching_is_finished_by_recovery(fresh, monkeypatch, n):
    ledger, delta = fresh
    crash_on_nth_replace(monkeypatch, n)  # after the commit point: some files moved, some not
    with pytest.raises(Crash):
        apply_delta(ledger, delta, "1001")
    monkeypatch.undo()
    assert tx.pending(ledger.root)
    assert ledger.recover() == "rolled_forward"
    assert not tx.pending(ledger.root)
    assert ledger.verify_chain() == [] and ledger.head()["seq"] == 1
    assert (ledger.root / "world_model.json").is_file() and list((ledger.root / "skills").glob("*.json"))
    with pytest.raises(LedgerError, match="already finalized"):  # the run is recorded once, never twice
        apply_delta(ledger, delta, "1001")


def test_apply_delta_recovers_a_crashed_write_before_anything_else(fresh, monkeypatch):
    ledger, delta = fresh
    crash_on_nth_replace(monkeypatch, 3)
    with pytest.raises(Crash):
        apply_delta(ledger, delta, "1001")
    monkeypatch.undo()
    with pytest.raises(LedgerError, match="already finalized"):
        apply_delta(ledger, delta, "1001")  # recovery ran first and completed the interrupted run
    assert ledger.verify_chain() == [] and ledger.head()["seq"] == 1


def test_head_is_applied_last_and_append_is_atomic(fresh, monkeypatch):
    ledger, _ = fresh
    order = []
    real = os.replace
    monkeypatch.setattr(tx.os, "replace", lambda src, dst, *a, **k: (order.append(Path(dst).name), real(src, dst, *a, **k))[1])
    ledger.append("77", "experiment", {})
    assert order[-1] == "head.json" and order[0] == "manifest.json"
    assert ledger.verify_chain() == [] and not tx.pending(ledger.root)


def test_recovery_refuses_a_tampered_staged_file_and_unsafe_paths(tmp_path):
    transaction = Transaction(tmp_path)
    transaction.put("a.json", "{}\n")
    with pytest.raises(TransactionError):
        transaction.put("../escape.json", "x")
    with pytest.raises(TransactionError):
        transaction.put("/abs.json", "x")
    with pytest.raises(TransactionError):
        transaction.put(".tx/files/x.json", "x")
    real = os.replace
    calls = {"n": 0}

    def crash_after_manifest(src, dst, *a, **k):
        calls["n"] += 1
        if calls["n"] == 2:
            raise Crash("kill")
        return real(src, dst, *a, **k)

    import ace.memory.transaction as module
    module.os.replace = crash_after_manifest
    try:
        with pytest.raises(Crash):
            transaction.commit()
    finally:
        module.os.replace = real
    (tmp_path / ".tx" / "files" / "a.json").write_text("{\"tampered\": true}\n")
    with pytest.raises(TransactionError, match="does not match"):
        tx.recover(tmp_path)
    assert json.loads((tmp_path / ".tx" / "manifest.json").read_text())["files"][0]["path"] == "a.json"
