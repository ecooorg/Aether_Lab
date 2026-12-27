"""Comparisons: a plain copy does not win, a planted improvement does, and the exam set stays hidden."""

from __future__ import annotations

import json
import shutil

import pytest

from tests.test_world_session import PLAIN, SHA, WORLD_VERSIONS, world
from world.compare import versions
from world.session.halves import Doubt

BETTER = '''
from world.baseline.genesis import Half as Plain


class Half(Plain):
    """A planted improvement: it uses its whole budget. The other one throws most of it away."""
'''
WORSE = '''
from world.baseline import plain
from world.baseline.genesis import Half as Plain


class Half(Plain):
    def solve(self, goals, others, ask, tools):
        tools.pay(int(tools.limit * 0.9995))
        return plain.solve(goals, [], ask, tools, None)
'''


def promise(**more) -> dict:
    return {
        "schema": "world-comparison@1", "id": "cmp-0001", "question": "q", "change": "c", "source": "outside",
        "champion": SHA, "challenger": "b" * 40, "other_half": SHA, "lab": SHA, "world": WORLD_VERSIONS,
        "measure": "matches", "threshold": "protocol", "set": "tuning-a", "seeds": [1, 2, 3, 4, 5],
        "budget": 3_000_000, "sessions": 1,
        "pairs": [], "confirmation": None, "verdict": None, "lesson": "", **more}


@pytest.fixture
def arena(tmp_path):
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    exam = [entry for entry in world(180, use="tuning-a") if int(entry.id[1:]) % 3]  # none leaves its rule later
    versions.store(bundle / "practice.jsonl", world(120))
    versions.store(bundle / "exam.jsonl", exam, 15)
    (bundle / "planted.json").write_text("[]")
    for name, text in (("better", BETTER), ("worse", WORSE), ("copy", WORSE)):
        (tmp_path / name).mkdir()
        (tmp_path / name / "__init__.py").write_text(text)

    def play(champion: str, challenger: str) -> tuple[dict, dict]:
        (bundle / "promise.json").write_text(json.dumps(promise()))
        folders = {side: {"genesis": tmp_path / name, "reverse": PLAIN / "reverse"}
                   for side, name in (("champion", champion), ("challenger", challenger))}
        sheets = {}
        for seed in range(1, 6):
            out = tmp_path / f"out-{champion}-{challenger}-{seed}"
            out.mkdir()
            versions.run(bundle, folders, seed, ["empty"], out, "genesis")
            sheets[seed] = json.loads((out / f"sheets-{seed}.json").read_text())
            shutil.rmtree(out / "work")
        return versions.finish(promise(), sheets, exam)

    return play, bundle


def test_a_copy_loses_and_a_planted_improvement_wins(arena):
    play, bundle = arena
    record, _ = play("worse", "copy")
    assert record["verdict"] == "lost" and all(p["champion"] == p["challenger"] for p in record["pairs"])
    record, more = play("worse", "better")
    assert record["verdict"] == "won" and more["paired_error"]["empty"] > 0
    record, _ = play("better", "worse")
    assert record["verdict"] == "lost"
    rows = [json.loads(line) for line in (bundle / "exam.jsonl").read_text().splitlines()]
    assert all(len(row["terms"]) == 15 for row in rows)


def pairs(champion, challenger, false=(0.5, 0.5), kind="empty", steps=100):
    return [{"seed": k, "memory": kind, "champion": a, "challenger": b, "champion_false_share": false[0],
             "challenger_false_share": false[1], "champion_steps": 100, "challenger_steps": steps}
            for k, (a, b) in enumerate(zip(champion, challenger, strict=True))]


@pytest.mark.parametrize(
    ("change", "error", "verdict"),
    [
        (pairs([100] * 5, [110] * 5), 4.0, "won"),
        (pairs([100] * 5, [110] * 5), 11.0, "lost"),  # may be chance
        (pairs([1000] * 5, [1012] * 5), 10.0, "won"),  # a small step counts
        (pairs([1000] * 5, [1009] * 5), 1.0, "lost"),  # below one percent
        (pairs([100] * 5, [130, 130, 130, 130, 100]), 1.0, "lost"),  # not better in every pair
        (pairs([100] * 5, [130] * 5, (0.5, 0.53)), 1.0, "lost"),  # too many false answers
        (pairs([100] * 5, [130] * 5) + pairs([100] * 5, [99] * 5, kind="champion"), 1.0, "lost"),
        (pairs([100] * 5, [130] * 5) + pairs([100] * 5, [100] * 5, kind="champion"), 1.0, "won"),
        (pairs([100] * 5, [100] * 5, steps=80), 1.0, "won"),  # as good for a fifth less
        (pairs([100] * 5, [99] * 5, steps=50), 1.0, "lost"),
    ],
)
def test_the_rules_of_winning(change, error, verdict):
    errors = {"empty": error, "champion": error}
    kept, matches = dict.fromkeys(errors, 0), dict.fromkeys(errors, 100)
    assert versions.judge_pairs(promise(), change, errors, kept, matches) == verdict


@pytest.mark.parametrize(
    ("challenger", "false", "verdict"),
    [
        ([140] * 5, (0.2, 0.23), "won"),  # 40 more right for about 17 more wrong
        ([140] * 5, (0.2, 0.3), "lost"),  # 40 more right for 35 more wrong
        ([101] * 5, (0.2, 0.25), "lost"),  # hardly more right, several more wrong
        ([140] * 5, (0.2, 1.0), "lost"),  # nothing but wrong answers
    ],
)
def test_more_wrong_answers_pass_only_when_bought_with_twice_as_many_right(challenger, false, verdict):
    change = pairs([100] * 5, challenger, false)
    kept = {"empty": challenger[0] - 100.0}
    assert versions.judge_pairs(promise(), change, {"empty": 1.0}, kept, {"empty": 100}) == verdict


def test_fewer_false_answers_must_not_cost_matches():
    less = pairs([0.6] * 5, [0.5] * 5, (0.6, 0.5))
    wanted = promise(measure="false_share")
    assert versions.judge_pairs(wanted, less, {"empty": 1.0}, {"empty": 0.0}, {"empty": 100}) == "won"
    assert versions.judge_pairs(wanted, less, {"empty": 1.0}, {"empty": -0.2}, {"empty": 100}) == "lost"


def test_withholding_may_cost_what_was_promised():
    less, all_ = pairs([0.6] * 5, [0.3] * 5, (0.6, 0.3)), {"empty": 200}
    wanted = promise(measure="false_share", may_lose=0.05)
    assert versions.judge_pairs(wanted, less, {"empty": 1.0}, {"empty": -10}, all_) == "won"
    assert versions.judge_pairs(wanted, less, {"empty": 1.0}, {"empty": -10.2}, all_) == "lost"


def test_forecasts_may_cost_no_more_matches_than_chance():
    skill, wanted = pairs([0.0] * 5, [0.4] * 5), promise(measure="forecast_skill")
    assert versions.judge_pairs(wanted, skill, {"empty": 2.0}, {"empty": -1.0}, {"empty": 100}) == "won"
    assert versions.judge_pairs(wanted, skill, {"empty": 2.0}, {"empty": -2.5}, {"empty": 100}) == "lost"


def test_planted_answers_are_put_to_the_critic():
    class Critic:
        def forecast(self, views, tools):
            return [0.1] * len(views)

        def criticise(self, answers, views, tools):
            return [Doubt(a.id, 0.9, doubted=a.size > 3) for a in answers]

    cases = [{"id": f"A00000{k}", "family": "f01", "terms": list(range(12)), "program": text}
             for k, text in enumerate(("n", "(add n (mul 2 n))"))]
    assert versions.doubts(Critic(), cases, 1000) == [False, True]


def test_a_switch_belongs_to_one_version(tmp_path):
    for wrong in (promise(without=["habits"]), promise(challenger=SHA)):
        with pytest.raises(SystemExit):
            versions.prepare(wrong, tmp_path, tmp_path / "out")


def test_a_comparison_is_run_once_and_completely(tmp_path):
    with pytest.raises(SystemExit):
        versions.prepare(promise(verdict="won"), tmp_path, tmp_path / "out")
    with pytest.raises(SystemExit):
        versions.finish(promise(), {1: {}}, [])
