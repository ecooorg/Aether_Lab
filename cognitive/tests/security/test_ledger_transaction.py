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


# ---- compaction is part of the same mechanism (0.31) -----------------------------------------------------------------

def _ledger_with_entries(tmp_path, count=6):
    from ace.memory import Ledger

    ledger = Ledger(tmp_path / "compact-ledger")
    ledger.root.mkdir()
    for index in range(count):
        ledger.append(str(500 + index), "experiment", {})
    return ledger


def _consistent(ledger, expected_head):
    assert not tx.pending(ledger.root)
    assert ledger.verify_chain() == [], ledger.verify_chain()
    seqs = [item["seq"] for item in ledger.entries()]
    assert seqs == list(range(1, expected_head + 1)), seqs  # no gap and, above all, no duplicate from snapshot plus loose file
    assert ledger.head()["seq"] == expected_head


def test_compaction_is_all_or_nothing_when_the_commit_point_fails(tmp_path, monkeypatch):
    from ace.memory.snapshots import compact

    ledger = _ledger_with_entries(tmp_path)
    before = snapshot(ledger.root)
    crash_on_nth_replace(monkeypatch, 1)
    with pytest.raises(Crash):
        compact(ledger.root, keep_recent=2)
    assert snapshot(ledger.root) == before
    _consistent(ledger, 6)


def test_a_crash_while_the_snapshot_is_switched_in_is_finished_by_recovery(tmp_path, monkeypatch):
    from ace.memory.snapshots import compact

    ledger = _ledger_with_entries(tmp_path)
    crash_on_nth_replace(monkeypatch, 2)  # after the commit point, before the snapshot is in place; no deletion has started
    with pytest.raises(Crash):
        compact(ledger.root, keep_recent=2)
    monkeypatch.undo()
    assert ledger.recover() == "rolled_forward"
    _consistent(ledger, 6)
    assert len(list((ledger.root / "entries").glob("*.json"))) == 2 and list((ledger.root / "snapshots").glob("snapshot-*.json"))


def test_a_crash_in_the_middle_of_the_deletions_is_finished_by_recovery(tmp_path, monkeypatch):
    from ace.memory.snapshots import compact

    ledger = _ledger_with_entries(tmp_path)
    real, calls = Path.unlink, {"n": 0}

    def unlink(self, *args, **kwargs):
        calls["n"] += 1
        if calls["n"] == 2:
            raise Crash("kill during deletions")
        return real(self, *args, **kwargs)

    monkeypatch.setattr(Path, "unlink", unlink)
    with pytest.raises(Crash):
        compact(ledger.root, keep_recent=2)
    monkeypatch.undo()
    assert tx.pending(ledger.root)
    assert any("unfinished" in problem for problem in ledger.verify_chain())  # snapshot and some loose entries both visible: flagged
    assert ledger.recover() == "rolled_forward"
    _consistent(ledger, 6)
    assert compact(ledger.root, keep_recent=2) is None  # nothing is left to fold


def test_compaction_recovers_a_crashed_write_before_it_looks_at_the_chain(tmp_path, monkeypatch):
    from ace.memory.snapshots import compact

    ledger = _ledger_with_entries(tmp_path, count=3)
    crash_on_nth_replace(monkeypatch, 2)  # an append crashes after its commit point: the entry file is not in place yet
    with pytest.raises(Crash):
        ledger.append("999", "experiment", {})
    monkeypatch.undo()
    assert tx.pending(ledger.root)
    compact(ledger.root, keep_recent=1)
    _consistent(ledger, 4)


def _link(link: Path, target: Path) -> None:
    try:
        os.symlink(target, link, target_is_directory=target.is_dir())
    except (OSError, NotImplementedError):
        pytest.skip("symbolic links are not available")


def test_a_symlinked_directory_cannot_redirect_a_write_outside_the_ledger(tmp_path):
    """Audit P1: ``_safe`` rejected ``..`` and absolute paths but not a link inside the ledger."""
    root, outside = tmp_path / "ledger", tmp_path / "outside"
    root.mkdir()
    outside.mkdir()
    _link(root / "skills", outside)
    transaction = Transaction(root)
    with pytest.raises(TransactionError):
        transaction.put("skills/evil.json", "{}")
    with pytest.raises(TransactionError):
        transaction.delete("skills/evil.json")
    assert list(outside.iterdir()) == [] and not (root / ".tx").exists()


def test_a_link_planted_after_staging_is_caught_when_the_files_are_moved_into_place(tmp_path):
    root, outside = tmp_path / "ledger", tmp_path / "outside"
    root.mkdir()
    outside.mkdir()
    transaction = Transaction(root)
    transaction.put("skills/a.json", "{}")
    (root / "skills").mkdir()
    (root / "skills").rmdir()
    _link(root / "skills", outside)  # appears between put() and commit()
    with pytest.raises(TransactionError):
        transaction.commit()
    assert list(outside.iterdir()) == []


def test_a_symlinked_file_pointing_outside_cannot_be_overwritten_or_deleted(tmp_path):
    root, outside = tmp_path / "ledger", tmp_path / "outside"
    root.mkdir()
    outside.mkdir()
    victim = outside / "victim.txt"
    victim.write_text("keep", encoding="utf-8")
    _link(root / "head.json", victim)
    transaction = Transaction(root)
    with pytest.raises(TransactionError):
        transaction.put("head.json", "{}")
    with pytest.raises(TransactionError):
        transaction.delete("head.json")
    assert victim.read_text(encoding="utf-8") == "keep"


def test_a_link_into_the_transaction_directory_is_rejected(tmp_path):
    root = tmp_path / "ledger"
    (root / ".tx").mkdir(parents=True)
    _link(root / "alias", root / ".tx")
    with pytest.raises(TransactionError):
        Transaction(root).put("alias/x.json", "{}")


def test_a_symlinked_transaction_directory_is_refused(tmp_path):
    root, outside = tmp_path / "ledger", tmp_path / "outside"
    root.mkdir()
    outside.mkdir()
    _link(root / ".tx", outside)
    transaction = Transaction(root)
    transaction.put("a.json", "{}")
    with pytest.raises(TransactionError):
        transaction.commit()
    with pytest.raises(TransactionError):
        tx.recover(root)
    assert list(outside.iterdir()) == []


def test_ordinary_nested_paths_and_links_that_stay_inside_still_work(tmp_path):
    root = tmp_path / "ledger"
    (root / "real").mkdir(parents=True)
    _link(root / "alias", root / "real")
    transaction = Transaction(root)
    transaction.put("skills/a.json", "{}")
    transaction.put("alias/b.json", "{}")
    transaction.commit()
    assert (root / "skills" / "a.json").is_file() and (root / "real" / "b.json").is_file() and not (root / ".tx").exists()
