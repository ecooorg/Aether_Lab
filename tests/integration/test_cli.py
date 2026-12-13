import json
from pathlib import Path

from ace.cli import main

ROOT = Path(__file__).resolve().parents[2]
CONFIG = str(ROOT / "experiments/configs/demonstrator.json")


def test_cli_refuses_without_changing_anything(learned, tmp_path):
    _, delta, _ = learned
    ledger = tmp_path / "ledger"
    ledger.mkdir()
    assert main(["finalize", "--delta", str(delta), "--ledger-dir", str(ledger), "--run-id", "999"]) == 2  # run id mismatch
    assert list(ledger.iterdir()) == []
    assert main(["finalize", "--delta", str(tmp_path / "nothing"), "--ledger-dir", str(ledger), "--run-id", "1001"]) == 2


def test_reproduce_refuses_a_different_config_or_state(learned, tmp_path):
    _, delta, record = learned
    other = tmp_path / "other.json"
    config = json.loads(Path(CONFIG).read_text())
    config["tasks"] = ["sum_even"]
    other.write_text(json.dumps(config))
    empty = tmp_path / "empty"
    empty.mkdir()
    assert main(["reproduce", "--record", str(delta / "record.json"), "--config", str(other), "--ledger-dir", str(empty), "--out-dir", str(tmp_path / "o")]) == 2
    advanced = tmp_path / "advanced"
    advanced.mkdir()
    from ace.memory.ledger import Ledger

    Ledger(advanced).append("1", "experiment", {})
    assert main(["reproduce", "--record", str(delta / "record.json"), "--config", CONFIG, "--ledger-dir", str(advanced), "--out-dir", str(tmp_path / "o2")]) == 2


def test_validate_state_reports_problems(learned, tmp_path):
    from ace.memory.ledger import apply_delta

    _, delta, _ = learned
    ledger_dir = tmp_path / "state"
    ledger_dir.mkdir()
    from ace.memory.ledger import Ledger

    apply_delta(Ledger(ledger_dir), delta, "1001")
    assert main(["validate-state", "--dir", str(ledger_dir)]) == 0
    (ledger_dir / "skills" / "sum_even.json").write_text("{}")
    assert main(["validate-state", "--dir", str(ledger_dir)]) == 2


def test_compact_and_evaluate_commands(tmp_path):
    from ace.memory.ledger import Ledger

    ledger = Ledger(tmp_path / "l")
    for index in range(1, 4):
        ledger.append(str(index), "experiment", {})
    assert main(["compact", "--ledger-dir", str(tmp_path / "l"), "--keep-recent", "1"]) == 0
    assert main(["compact", "--ledger-dir", str(tmp_path / "l"), "--keep-recent", "1"]) == 0
    small = tmp_path / "small.json"
    config = json.loads(Path(CONFIG).read_text())
    config["tasks"] = ["sorted_unique", "sum_even"]
    small.write_text(json.dumps(config))
    out = tmp_path / "report"
    assert main(["evaluate", "--config", str(small), "--seeds", "0", "--samples", "500", "--out", str(out)]) == 0
    assert "| ace |" in (out / "evaluation.md").read_text()
    assert json.loads((out / "evaluation.json").read_text())["schema"] == "ace-evaluation@1"


def test_an_experiment_superseded_by_another_one_is_dropped_without_an_error(learned, tmp_path):
    from ace.memory.ledger import Ledger

    _, delta, _ = learned
    moved_on = tmp_path / "moved_on"
    moved_on.mkdir()
    Ledger(moved_on).append("5", "experiment", {})  # another experiment was recorded after this one started from an empty ledger
    assert main(["finalize", "--delta", str(delta), "--ledger-dir", str(moved_on), "--run-id", "1001"]) == 3
    assert [item["run_id"] for item in Ledger(moved_on).entries()] == ["5"]  # nothing was written
    assert main(["finalize", "--delta", str(delta), "--ledger-dir", str(moved_on), "--run-id", "999"]) == 2  # a real refusal stays an error


def test_the_finalizer_treats_exit_code_3_as_a_notice_not_a_failure():
    text = (ROOT / ".github/workflows/ace_finalize_ledger.yml").read_text()
    assert 'rc=$?' in text and '"$rc" = "3"' in text and "::notice::Superseded" in text
