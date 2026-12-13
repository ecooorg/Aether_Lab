"""Stored skills, the world model and head.json must agree with the hash chain (0.32)."""

import json

import pytest

from ace.memory.ledger import Ledger, LedgerError, apply_delta


@pytest.fixture()
def finalized(tmp_path, learned):
    _, delta, _ = learned
    root = tmp_path / "state"
    root.mkdir()
    ledger = Ledger(root)
    apply_delta(ledger, delta, "1001")
    return ledger


def test_a_clean_state_passes(finalized):
    assert finalized.verify_chain() == [] and finalized.verify_state() == []
    finalized.load_registry()
    assert finalized.load_world_model() is not None


def test_the_entry_records_the_world_model_digest(finalized):
    assert len(finalized.declared_world_digest() or "") == 64


def test_a_changed_skill_is_refused_on_load(finalized):
    path = next((finalized.root / "skills").glob("*.json"))
    data = json.loads(path.read_text())
    data["version"] = data["version"] + 7  # still a valid skill, but not the one the ledger recorded
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    assert any("does not match the digest" in problem for problem in finalized.verify_skills())
    with pytest.raises(LedgerError):
        finalized.load_registry()


def test_a_deleted_or_an_unrecorded_skill_is_found(finalized):
    skills = sorted((finalized.root / "skills").glob("*.json"))
    extra = finalized.root / "skills" / "intruder.json"
    extra.write_text(skills[0].read_text().replace(skills[0].stem, "intruder"))
    assert any("not declared" in problem for problem in finalized.verify_skills())
    extra.unlink()
    skills[0].unlink()
    assert any("file is missing" in problem for problem in finalized.verify_skills())


def test_a_changed_or_missing_world_model_is_refused(finalized):
    path = finalized.root / "world_model.json"
    original = path.read_text()
    data = json.loads(original)
    data["transitions"]["records"] = data["transitions"]["records"][:-1]
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    assert finalized.verify_world_model()
    with pytest.raises(LedgerError):
        finalized.load_world_model()
    path.unlink()
    assert any("missing" in problem for problem in finalized.verify_world_model())
    path.write_text(original)
    assert finalized.verify_world_model() == []


def test_apply_delta_refuses_a_tampered_state(finalized, learned):
    _, delta, _ = learned
    path = finalized.root / "world_model.json"
    path.write_text(path.read_text().replace('"records"', '"records" ', 1) if False else "{}")
    with pytest.raises(LedgerError):
        apply_delta(finalized, delta, "1002")


def test_a_legacy_head_entry_without_the_digest_skips_only_the_world_check(tmp_path):
    ledger = Ledger(tmp_path)
    ledger.append("1", "experiment", {})
    (tmp_path / "world_model.json").write_text("{}")
    assert ledger.verify_state() == []


def test_a_missing_head_file_is_a_problem(finalized):
    (finalized.root / "head.json").unlink()
    assert "head.json is missing" in finalized.verify_chain()


def test_a_malformed_head_file_is_a_problem(finalized):
    head = finalized.root / "head.json"
    for text in ("not json", "[]", '{"seq": 1}', '{"seq": "1", "hash": "x"}', '{"seq": true, "hash": "x"}',
                 json.dumps({**finalized.head(), "extra": 1})):
        head.write_text(text)
        assert finalized.verify_chain(), text
    head.write_text(json.dumps(finalized.head()))
    assert finalized.verify_chain() == []


def test_an_empty_ledger_needs_no_head_file(tmp_path):
    assert Ledger(tmp_path).verify_chain() == []


def test_recovery_refuses_a_state_that_does_not_match_the_chain(finalized, monkeypatch):
    import ace.memory.ledger as module

    monkeypatch.setattr(module, "recover", lambda root: "rolled_forward")
    (finalized.root / "world_model.json").write_text("{}")
    with pytest.raises(LedgerError):
        finalized.recover()
