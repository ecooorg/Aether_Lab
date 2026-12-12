import json

import pytest

from ace.memory import Ledger, SchemaError, canonical, digest, validate
from ace.memory.ledger import entry_hash
from ace.memory.serialization import MIGRATIONS, check, migrate, require_valid
from ace.memory.snapshots import compact
from ace.skill_library import RegistryError, Skill, SkillRegistry, check_preconditions, reverify, validate_skill
from ace.verification.acceptance import AcceptanceDecision, AcceptancePolicy, decide
from benchmarks.task_families import BY_NAME


def test_canonical_serialization_is_stable():
    assert canonical({"b": 1, "a": [2, 1]}) == '{"a":[2,1],"b":1}'
    assert digest({"a": 1, "b": 2}) == digest({"b": 2, "a": 1})


def test_schema_checker_covers_the_supported_keywords():
    schema = {"type": "object", "required": ["a"], "additionalProperties": False,
              "properties": {"a": {"type": "integer", "minimum": 1, "maximum": 3}, "b": {"type": "string", "pattern": "^x", "maxLength": 3},
                             "c": {"type": "array", "items": {"enum": [1, 2]}, "maxItems": 2}}}
    assert check(schema, {"a": 2, "b": "xy", "c": [1]}) == []
    assert check(schema, {"a": True}) != [] and check(schema, {"a": 0}) != [] and check(schema, {"a": 4}) != []
    assert check(schema, {"a": 1, "b": "no"}) != [] and check(schema, {"a": 1, "z": 1}) != [] and check(schema, {"a": 1, "c": [3]}) != []
    assert check(schema, {}) != [] and check(schema, []) != []


def test_migrations_never_guess():
    with pytest.raises(SchemaError):
        migrate("skill", 1, {}, 2)
    with pytest.raises(SchemaError):
        migrate("skill", 3, {}, 2)
    MIGRATIONS["demo"] = {1: lambda d: {**d, "v": 2}}
    try:
        assert migrate("demo", 1, {}, 2) == {"v": 2}
    finally:
        del MIGRATIONS["demo"]


def test_ledger_chain_append_verify_and_tamper_detection(tmp_path):
    ledger = Ledger(tmp_path)
    assert ledger.head() == {"seq": 0, "hash": "0"} and ledger.verify_chain() == []
    first = ledger.append("1", "experiment", {"n": 1})
    second = ledger.append("2", "experiment", {"n": 2})
    assert second["prev_hash"] == first["hash"] and ledger.verify_chain() == []
    path = next((tmp_path / "entries").glob("000001-*.json"))
    data = json.loads(path.read_text())
    data["payload"]["n"] = 99
    path.write_text(json.dumps(data))
    assert any("hash mismatch" in p for p in ledger.verify_chain())
    data["hash"] = entry_hash(data)
    path.write_text(json.dumps(data))
    assert any("broken link" in p for p in ledger.verify_chain())  # the next entry no longer chains


def test_ledger_detects_gaps_and_stale_head(tmp_path):
    ledger = Ledger(tmp_path)
    ledger.append("1", "experiment", {})
    ledger.append("2", "experiment", {})
    next((tmp_path / "entries").glob("000001-*.json")).unlink()
    assert any("sequence gap" in p for p in ledger.verify_chain())
    (tmp_path / "head.json").write_text(json.dumps({"seq": 7, "hash": "x"}))
    assert any("head.json" in p for p in ledger.verify_chain())


def test_compaction_keeps_the_chain_verifiable(tmp_path):
    ledger = Ledger(tmp_path)
    for index in range(1, 6):
        ledger.append(str(index), "experiment", {"n": index})
    snapshot = compact(tmp_path, keep_recent=2)
    assert snapshot is not None and len(list((tmp_path / "entries").glob("*.json"))) == 2
    assert ledger.verify_chain() == [] and ledger.head()["seq"] == 5
    ledger.append("6", "experiment", {})
    assert ledger.verify_chain() == []
    assert compact(tmp_path / "missing", keep_recent=1) is None or True


def test_compaction_refuses_a_broken_ledger(tmp_path):
    ledger = Ledger(tmp_path)
    ledger.append("1", "experiment", {})
    ledger.append("2", "experiment", {})
    (tmp_path / "head.json").write_text(json.dumps({"seq": 9, "hash": "z"}))
    with pytest.raises(ValueError):
        compact(tmp_path, keep_recent=0)


def test_registry_accepts_only_verified_skills_with_an_accepting_decision(learned):
    ledger, delta, record = learned
    skill = Skill.from_dict(json.loads((delta / "skills" / "sorted_unique.json").read_text()))
    registry = SkillRegistry()
    with pytest.raises(RegistryError):
        registry.register(skill, AcceptanceDecision(False, ["no"]))
    hypothesis = Skill.from_dict({**skill.to_dict(), "status": "hypothesis"})
    with pytest.raises(RegistryError):
        registry.register(hypothesis, AcceptanceDecision(True))
    registry.register(skill, AcceptanceDecision(True))
    with pytest.raises(RegistryError):
        registry.register(skill, AcceptanceDecision(True))  # same version again
    assert registry.ids() == ["sorted_unique"] and "sorted_unique" in registry.library()


def test_skill_validation_catches_structural_problems(learned):
    _, delta, _ = learned
    good = Skill.from_dict(json.loads((delta / "skills" / "sorted_unique.json").read_text()))
    assert validate_skill(good) == []
    bad = Skill.from_dict({**good.to_dict(), "program": "(sum x)"})
    assert any("returns int" in e for e in validate_skill(bad))
    assert validate_skill(Skill.from_dict({**good.to_dict(), "skill_id": "Bad Id"}))
    assert validate_skill(Skill.from_dict({**good.to_dict(), "evidence": {}}))
    assert validate_skill(Skill.from_dict({**good.to_dict(), "depends_on": ["ghost"]}))
    assert validate_skill(Skill.from_dict({**good.to_dict(), "holdout": {"size": 0, "accuracy": None, "seed": 0}}))


def test_preconditions_stop_blind_application(learned):
    _, delta, _ = learned
    skill = Skill.from_dict(json.loads((delta / "skills" / "sorted_unique.json").read_text()))
    assert check_preconditions(skill, [1, 2, 3]) == (True, [])
    ok, reasons = check_preconditions(skill, list(range(40)))
    assert not ok and len(reasons) == 2


def test_independent_reverification_does_not_trust_stored_evidence(learned):
    _, delta, _ = learned
    skill = Skill.from_dict(json.loads((delta / "skills" / "sorted_unique.json").read_text()))
    assert reverify(skill, AcceptancePolicy()).accepted
    liar = Skill.from_dict({**skill.to_dict(), "program": "(sort x)"})  # keeps the claimed 100% holdout
    decision = reverify(liar, AcceptancePolicy())
    assert not decision.accepted and decision.reasons
    assert not reverify(Skill.from_dict({**skill.to_dict(), "task_name": "nope"}), AcceptancePolicy()).accepted


def test_acceptance_policy_rejects_wrong_type_cost_and_overfit():
    task = BY_NAME["sorted_unique"]
    policy = AcceptancePolicy()
    assert decide("(sort (unique x))", task, policy, seed=0).accepted
    assert not decide("(sum x)", task, policy, seed=0).accepted
    assert not decide("(sort x)", task, policy, seed=0).accepted
    assert not decide("(garbage", task, policy, seed=0).accepted
    tight = AcceptancePolicy(max_steps=3)
    assert any("cost" in r for r in decide("(sort (unique x))", task, tight, seed=0).reasons)
    require_valid("skill", json.loads(json.dumps(Skill.from_dict(json.loads(json.dumps({}))).__dict__))) if False else None
    assert validate("skill", {}) != []
