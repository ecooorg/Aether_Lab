import json
import random

from island import rules, rulesmith
from island.run import life, raised_by

BASE = "ideas.barren+hard+hindsight+hunger+kin+letter+out+rested+stirred"


def short(learner):
    out = life("learner", 901, "rule", days=2, day_steps=500, learner=learner)
    return {k: v for k, v in out.items() if k not in ("seconds", "learner")}


def test_with_the_hand_written_rules_the_agent_is_the_same(tmp_path, monkeypatch):
    (tmp_path / "t.json").write_text(json.dumps({"rules": [rules.DEFAULT]}), encoding="utf-8")
    monkeypatch.setattr(rules, "SETS", tmp_path)
    assert short(f"ruled.t-0.{BASE}") == short(BASE)


def test_a_changed_place_reaches_the_agent(tmp_path, monkeypatch):
    (tmp_path / "t.json").write_text(json.dumps({"rules": [{"weight": ["c", 4]}]}), encoding="utf-8")
    monkeypatch.setattr(rules, "SETS", tmp_path)
    agent = raised_by(f"ruled.t-0.{BASE}")(1)
    assert agent._weight("heat", (0, 0, 0), (None,), 1.0) == 4


def test_what_is_not_of_the_language_is_refused():
    assert rules.check({"worth": ["f", "laws"]}) and rules.check({"worth": ["exec", "x", "y"]})
    assert rules.check({"eyes": ["c", 1]}) and rules.check({"worth": ["c", "1"]})
    assert rules.check(rules.DEFAULT) == []


def test_changes_stay_in_the_language():
    dice, made = random.Random(3), dict(rules.DEFAULT)
    for _ in range(2000):
        made = rules.mutate(made, dice)
        assert rules.check(made) == []


def test_the_kept_rounds_are_in_the_language():
    for path in rules.SETS.glob("*.json"):
        for n in range(len(json.loads(path.read_text(encoding="utf-8"))["rules"])):
            rules.load(f"{path.stem}-{n}")


def test_the_network_learns_which_changes_gain():
    dice = random.Random(5)
    sets = [rules.mutate(rules.DEFAULT, dice) for _ in range(120)]
    gain = [float("lone" in json.dumps(s)) for s in sets]
    made = rulesmith.following(list(zip(sets, gain, strict=True)), 12, 1)
    assert made[0] == rules.DEFAULT and len(made) == 13 and all(rules.check(s) == [] for s in made)
    assert sum("lone" in json.dumps(s) for s in made[1:]) >= 8


def test_the_agent_can_be_told_to_forget_what_is_contradicted(tmp_path, monkeypatch):
    (tmp_path / "t.json").write_text(json.dumps({"rules": [{"drop": ["c", 1], "again": ["f", "fresh"]}]}))
    monkeypatch.setattr(rules, "SETS", tmp_path)
    dropped = []
    monkeypatch.setattr(rules.Ruled, "refuted", lambda self, verb, old, new: dropped.append(verb))
    short(f"ruled.t-0.{BASE}")
    assert dropped


def test_a_round_follows_one_drawn_in_an_older_language():
    old = [({"worth": ["f", "own"], "again": ["c", 0.0], "weight": ["c", n % 3]}, n % 2) for n in range(30)]
    assert all(rules.check(s) == [] for s in rulesmith.following(old, 20, 1))
