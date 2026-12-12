import json
from pathlib import Path

from benchmarks.task_families import BASE_BY_NAME, BY_NAME
from benchmarks.task_families.generated import FAMILY_SIZE, PROBES, family, lookup


def _signature(task):
    return tuple(tuple(v) if isinstance(v, list) else v for v in (task.check(list(p)) for p in PROBES))


def test_families_are_deterministic_distinct_and_new():
    first, second = family(3), family(3)
    assert [t.name for t in first] == [f"g3_{i}" for i in range(FAMILY_SIZE)]
    assert [_signature(t) for t in first] == [_signature(t) for t in second]
    known = {_signature(t) for t in BASE_BY_NAME.values()}
    generated = [_signature(t) for seed in (1, 2, 3) for t in family(seed)]
    assert len(set(generated)) == len(generated) and not set(generated) & known
    assert all(len(set(sig)) >= 3 for sig in generated)


def test_registry_resolves_generated_names_and_rejects_others():
    assert BY_NAME["g2_4"].name == "g2_4" and "g2_4" in BY_NAME
    assert lookup("g2_6") is None and lookup("g0_1") is None and "g12345_1" not in BY_NAME and BY_NAME.get("nope") is None


def test_curriculum_config_and_conductor_default():
    config = json.loads(Path("experiments/configs/curriculum_v1.json").read_text(encoding="utf-8"))
    assert config["curriculum"] is True and config["tasks"] == ["curriculum"]
    conductor = json.loads(Path(".github/ace-conductor.json").read_text(encoding="utf-8"))
    assert conductor["experiment_config"] == "experiments/configs/curriculum_v1.json"


def test_a_curriculum_run_learns_the_family_that_follows_the_ledger_head(tmp_path):
    from ace.cli import main

    ledger, out = tmp_path / "ledger", tmp_path / "delta"
    ledger.mkdir()
    assert main(["run-experiment", "--config", "experiments/configs/curriculum_v1.json", "--ledger-dir", str(ledger),
                 "--out-dir", str(out), "--seed", "0", "--run-id", "5"]) == 0
    record = json.loads((out / "record.json").read_text(encoding="utf-8"))
    assert {a["task"] for a in record["actions"]} <= {f"g1_{i}" for i in range(FAMILY_SIZE)} and record["actions"]
    assert main(["finalize", "--delta", str(out), "--ledger-dir", str(ledger), "--run-id", "5"]) == 0
