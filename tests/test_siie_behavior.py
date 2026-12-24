"""The evolution exam: isolation, honest scoring outside the measured code, and the decision rule."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ops" / "siie"))
import behavior  # noqa: E402
import exam_tasks  # noqa: E402

SEED = b"s" * 32
ROOT = Path(__file__).resolve().parents[1]


def local(script: str, tree: Path | None = None) -> behavior.Session:
    return behavior.Session([sys.executable, "-I", "-B", str(behavior.HERE / script)] + ([str(tree)] if tree else []))


def reverse_tree(tmp_path: Path, predict: str = "", choose: str = "return sorted(tasks)[0]") -> Path:
    core = tmp_path / "aether/core"
    core.mkdir(parents=True, exist_ok=True)
    (tmp_path / "scripts").mkdir(exist_ok=True)
    predict = predict or 'return {"p_validated": 0.3, "expected_fitness": 0.3}'
    (core / "outcome_predictor.py").write_text(f"def predict(history, target, metric_id):\n    {predict}\n")
    (tmp_path / "scripts/lab_submit.py").write_text(
        f"def choose_task(tasks, records, rng, skip=frozenset()):\n    {choose}\n\n"
        "def forecast(records, task_id, tasks=None):\n    return 0.5\n"
    )
    return tmp_path


def genesis_tree(tmp_path: Path, body: str) -> Path:
    (tmp_path / "scripts").mkdir(exist_ok=True)
    (tmp_path / "scripts/lab_submit.py").write_text(f"def solve(task, limit=3):\n    {body}\n")
    return tmp_path


def archives(tree: Path) -> list[float]:
    with local("behavior_child.py", tree) as agent:
        agent.tell({"family": "reverse"})
        return behavior.archive_values(agent, SEED, "screen", 2)


def solves(tree: Path) -> list[float]:
    with local("behavior_child.py", tree) as agent, local("judge_child.py") as judge:
        agent.tell({"family": "genesis"})
        return behavior.solve_values(agent, judge, SEED, "screen", "composed", 4)


def test_containers_get_no_network_no_write_access_and_no_environment(tmp_path: Path):
    for command in (
        behavior.container(behavior.HERE / "behavior_child.py", "n", tmp_path),
        behavior.container(behavior.HERE / "judge_child.py", "n"),
    ):
        text = " ".join(command)
        for flag in ("--network none", "--read-only", "--cap-drop ALL", "--user 65534:65534", "no-new-privileges"):
            assert flag in text
        mounts = [command[i + 1] for i, part in enumerate(command) if part == "-v"]
        assert "-e" not in command and all(mount.endswith(":ro") for mount in mounts)


def test_the_steps_that_run_candidates_hold_no_secret():
    text = (ROOT / ".github/workflows/siie-behavior-evaluate.yml").read_text()
    for step in text.split("      - name: "):
        if "ops/siie/behavior.py" in step:
            assert "secrets." not in step


def test_a_forged_report_changes_nothing_and_nonsense_is_a_failure(tmp_path: Path):
    honest = archives(reverse_tree(tmp_path))
    forged = archives(reverse_tree(tmp_path, 'return {"p_validated": 0.3, "expected_fitness": 0.3, "score": 99}'))
    assert honest == forged and len(honest) == 2
    with pytest.raises(behavior.Broken):
        archives(reverse_tree(tmp_path, 'return {"p_validated": 7, "expected_fitness": 0.2}'))


def test_the_measured_code_never_holds_the_outcome_it_predicts(tmp_path: Path):
    body = (
        'assert [row["attempt_count"] for row in history] == list(range(len(history)))\n'
        '    return {"p_validated": 0.5, "expected_fitness": 0.2}'
    )
    assert archives(reverse_tree(tmp_path, body))


def test_only_correct_programs_score_and_the_first_place_counts_most(tmp_path: Path):
    wrong = 'def " + task["function"] + "(values):\\n    return 12345\\n'
    assert solves(genesis_tree(tmp_path, f'return ["{wrong}"]')) == [0.0] * 4
    item = exam_tasks.solve_task(SEED, "screen", "composed", 0)
    assert "answers" not in item["public"] and len(item["public"]["examples"]) == exam_tasks.EXAMPLES


def test_a_submitted_program_that_breaks_the_rules_or_never_ends_scores_nothing(tmp_path: Path, monkeypatch):
    head = 'def " + task["function"] + "(values):\\n    '
    assert solves(genesis_tree(tmp_path, f'return ["{head}import os\\n    return 1\\n", 5, None]')) == [0.0] * 4
    with local("judge_child.py") as judge:
        slow = judge.ask(
            {"source": "def f(values):\n    while True:\n        pass\n", "function": "f", "inputs": [[1]]}
        )
        fine = judge.ask(
            {"source": "def f(values):\n    return sum(values)\n", "function": "f", "inputs": [[1, 2], []]}
        )
    assert "error" in slow and fine == {"outputs": [3, 0]}


def test_task_choice_is_worth_its_new_accepted_answers(tmp_path: Path):
    def play(choose: str) -> list[float]:
        with local("behavior_child.py", reverse_tree(tmp_path, choose=choose)) as agent:
            agent.tell({"family": "reverse"})
            return behavior.choice_values(agent, SEED, "screen", 6)

    stuck, spread = play("return sorted(tasks)[0]"), play("return rng.choice(sorted(tasks))")
    assert sum(spread) > sum(stuck) and play("return None") == [0.0] * 6
    with pytest.raises(behavior.Broken):
        play("return 'invented'")


def test_every_run_draws_other_tasks_and_both_trees_get_the_same():
    def text(seed: bytes, stage: str) -> list[str]:
        return [exam_tasks.solve_task(seed, stage, "composed", i)["public"]["description"] for i in range(6)]

    assert text(SEED, "screen") == text(SEED, "screen")
    assert len({tuple(text(seed, stage)) for seed in (SEED, b"t" * 32) for stage in behavior.STAGES}) == 4


def values(gains: dict[str, list[float]]) -> dict[str, tuple[dict, dict]]:
    base = {name: [0.0] * len(rows) for name, rows in gains.items()}
    return {stage: (base, gains) for stage in behavior.STAGES}


def test_the_decision_needs_a_clear_gain_and_no_clear_loss():
    good, flat, bad = [0.5] * 10, [0.0] * 10, [-0.5] * 10

    def status(**gains: list[float]) -> str:
        return behavior.compare_values(
            "genesis", values({"solving": flat, "families": flat, "composed": flat, "parents": flat, **gains})
        )["status"]

    assert status() == "NOT_IMPROVED"
    assert status(solving=good) == "IMPROVED"
    assert status(solving=good, parents=bad) == "NOT_IMPROVED"
    assert status(solving=good, composed=bad) == "NOT_IMPROVED"  # better at known kinds, worse at new ones
    assert status(families=good) == "NOT_IMPROVED"
    assert status(solving=[0.5, 0.5, 0.5] + [0.0] * 7) == "NOT_IMPROVED"  # three lucky tasks prove nothing
    assert status(parents=[0.0001] * 200) == "NOT_IMPROVED"  # certain, but too small to matter
    one_stage = {**values({"solving": good}), "confirm": ({"solving": flat}, {"solving": flat})}
    assert behavior.compare_values("genesis", one_stage)["status"] == "NOT_IMPROVED"


def test_flip_p_is_exact_for_small_and_right_for_large_samples():
    assert behavior.flip_p([]) == behavior.flip_p([0.0, -1.0]) == 1.0
    assert behavior.flip_p([1.0] * 6) == 1 / 64
    assert behavior.flip_p([1.0] * 40) < 0.001 and 0.3 < behavior.flip_p([1.0, -1.0] * 20 + [1.0]) < 0.6


def test_a_broken_candidate_is_rejected_and_a_judged_one_gets_no_second_exam(tmp_path: Path, monkeypatch):
    def run(tree: Path, *_: object) -> dict:
        if tree.name == "new":
            raise behavior.Broken("no_answer")
        return {"parents": [0.0]}

    assert behavior.compare(Path("base"), Path("new"), "genesis", SEED, None, run)["status"] == "REJECTED"
    monkeypatch.setattr(
        behavior,
        "validate",
        lambda *_: {
            "twin": "twin_genesis",
            "parent_tree_sha256": "p",
            "candidate_tree_sha256": "c",
            "task_id": "t",
            "package_id": "k",
        },
    )
    monkeypatch.setattr(behavior, "manifest_tree", lambda _: "p")
    (tmp_path / "c.json").write_text("{}")
    with pytest.raises(ValueError, match="already_judged"):
        behavior.verdict(Path("new"), Path("x"), Path("base"), SEED, None, run, tmp_path)

    # The run ends green, because refusing is the right answer, and its verdict cannot promote anything.
    monkeypatch.setattr(behavior, "probe", lambda _: None)
    out = tmp_path / "out/behavior.json"
    arguments = ["--baseline", "base", "--candidate", "new", "--proposal", "x", "--judged", str(tmp_path)]
    monkeypatch.setattr(sys, "argv", ["behavior.py", *arguments, "--out", str(out)])
    assert behavior.main() == 0
    assert json.loads(out.read_text())["status"] == "REFUSED"


def git(root: Path, *args: str) -> None:
    who = ["-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run(["git", "-C", str(root), *who, *args], check=True, capture_output=True)


def commit_twin(root: Path, text: str) -> str:
    folder = root / "twin_genesis"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "a.py").write_text(text)
    row = {"path": "a.py", "sha256": hashlib.sha256(text.encode()).hexdigest()}
    (folder / "MANIFEST.json").write_text(json.dumps({"files": [row]}))
    git(root, "add", "-A")
    git(root, "commit", "-qm", "twin")
    return behavior.manifest_tree(folder)


def promoted_twin(tmp_path: Path) -> tuple[Path, dict]:
    root = tmp_path / "agent"
    root.mkdir()
    git(root, "init", "-q")
    before, after = commit_twin(root, "x = 1\n"), commit_twin(root, "x = 2\n")
    return root, {"twin": "twin_genesis", "parent_tree_sha256": before, "candidate_tree_sha256": after}


@pytest.mark.parametrize(("change", "status"), [(0.0, "PASSED"), (0.2, "PASSED"), (-0.2, "FAILED")])
def test_a_promoted_twin_must_not_be_worse_than_it_was(tmp_path: Path, change: float, status: str):
    root, receipt = promoted_twin(tmp_path)
    seen = []

    def run(tree: Path, *_: object) -> dict:
        text = (tree / "a.py").read_text()
        seen.append(text)
        return {"parents": [0.5 + (change if text == "x = 2\n" else 0.0)] * 40}

    result = behavior.post_check(root, receipt, SEED, tmp_path / "old", None, run)
    assert result["status"] == status and set(seen) == {"x = 1\n", "x = 2\n"}
    assert result["gain_repeated"] is (change > 0)


def test_the_post_check_answers_only_about_the_judged_files(tmp_path: Path):
    root, receipt = promoted_twin(tmp_path)

    def broken(tree: Path, *_: object) -> dict:
        if tree.parent == root:
            raise behavior.Broken("no_answer")
        return {"parents": [0.5] * 40}

    assert behavior.post_check(root, receipt, SEED, tmp_path / "o1", None, broken)["status"] == "FAILED"
    with pytest.raises(ValueError, match="parent_tree_not_found"):
        behavior.post_check(root, receipt | {"parent_tree_sha256": "0" * 64}, SEED, tmp_path / "o2")
    (root / "twin_genesis/extra.py").write_text("")
    assert behavior.post_check(root, receipt, SEED, tmp_path / "o3")["reason"] == "the twin is not the judged candidate"


def test_the_watch_finds_pending_promotions_without_a_fresh_answer(tmp_path: Path):
    import post_check_watch as watch

    for name, state, day in (("a", "pending", "24"), ("b", "passed", "20"), ("c", "pending", "22")):
        path = tmp_path / f"reverse/twin_generations/twin_revers/promotions/{name}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"post_check": state, "promoted_at": f"2026-12-{day}T10:00:00+00:00", "n": name}))
    assert [(who, receipt["n"]) for who, receipt in watch.pending(tmp_path)] == [("reverse", "c"), ("reverse", "a")]
    receipt = {"promoted_at": "2026-12-24T10:00:00+00:00"}
    assert not watch.answered(receipt, [{"created_at": "2026-12-23T10:00:00Z"}])
    assert watch.answered(receipt, [{"created_at": "2026-12-24T11:00:00Z"}])
