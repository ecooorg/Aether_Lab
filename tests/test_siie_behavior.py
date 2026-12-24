from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ops" / "siie"))
import behavior  # noqa: E402

anchor = behavior.anchor

PREDICTOR = """
def predict(history, target, metric_id):
    {body}
"""


def _score(tmp_path: Path, body: str) -> dict:
    package = tmp_path / "aether/core"
    package.mkdir(parents=True, exist_ok=True)
    (package / "outcome_predictor.py").write_text(PREDICTOR.format(body=body))
    command = [sys.executable, "-I", "-B", str(behavior.HERE / "behavior_child.py"), str(tmp_path)]
    return behavior.score(command, "reverse", anchor.reverse_tasks(anchor.DEV_SEED, "t", 0, 2))


def test_the_container_gets_no_network_and_no_write_access(tmp_path: Path):
    command = behavior.container(tmp_path, behavior.HERE / "behavior_child.py", "n")
    text = " ".join(command)
    for flag in ("--network none", "--read-only", "--cap-drop ALL", "--user 65534:65534"):
        assert flag in text
    assert "-e" not in command and ":ro" in command[command.index("-v") + 1]


def test_scoring_happens_outside_the_measured_code(tmp_path: Path):
    honest = _score(tmp_path, 'return {"p_validated": 0.3, "expected_fitness": 0.3}')
    assert honest["ok"] and honest["tasks"] == 2
    # A forged report cannot raise the score: only predictions are read.
    forged = _score(tmp_path, 'return {"p_validated": 0.3, "expected_fitness": 0.3, "score": 99}')
    assert forged["score"] == honest["score"]


def test_the_measured_code_never_holds_the_outcome_it_predicts(tmp_path: Path):
    # History must end before the attempt being predicted: attempt numbers are consecutive.
    body = 'assert [row["attempt_count"] for row in history] == list(range(len(history)))\n' \
           '    return {"p_validated": 0.5, "expected_fitness": 0.2}'
    assert _score(tmp_path, body)["ok"]


def test_impossible_prediction_is_a_failure(tmp_path: Path):
    assert not _score(tmp_path, 'return {"p_validated": 7, "expected_fitness": 0.2}')["ok"]


def test_improved_needs_a_gain_on_both_task_sets(tmp_path: Path):
    def run(scores: dict):
        return lambda tree, family, seed, stream: {"ok": True, "score": scores[(tree.name, stream)]}

    base = {("base", stream): 0.0 for stream in behavior.STREAMS}
    both = {**base, **{("new", stream): 0.1 for stream in behavior.STREAMS}}
    one = {**both, ("new", behavior.STREAMS[1]): 0.0}
    for scores, status in ((both, "IMPROVED"), (one, "NOT_IMPROVED")):
        result = behavior.compare(Path("base"), Path("new"), "reverse", b"s", 0.01, run(scores))
        assert result["status"] == status
