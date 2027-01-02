"""Rewritten pieces of the agent: unchanged they change nothing, and a round counts what each set gained."""

import json
import random
import re

import pytest

pytest.importorskip("numpy")

from island import evolve, moments, pieces, succession  # noqa: E402
from island.moments import grown, went_on  # noqa: E402
from island.physics import VERBS  # noqa: E402
from island.run import life  # noqa: E402
from island.world import DAY  # noqa: E402

BASE = "theorist.hard+blend+reader"
PARTS = "hard+hindsight+hunger+kin+out+rested+stirred+blend+reader"


def test_pieces_as_they_stand_live_the_same_life():
    lives = [life("learner", 71031, "rule", days=2, day_steps=120, learner=name + PARTS)
             for name in ("theorist.", "own.present-0.theorist.")]
    for one in lives:
        one.pop("seconds")
    assert lives[0] == lives[1]


def test_a_written_out_present_piece_is_the_present_one():
    """`trust` and `shown` written as another formula that says the same: the whole way through the pieces is walked."""
    same = {"trust": ["if", ["gt", ["f", "stale"], ["c", 0.5]], ["c", 0.0], ["c", 2.0]], "shown": ["c", 2.0],
            "share": ["mul", ["c", 0.5], ["c", 1.0]], "ask": ["add", ["f", "own"], ["c", 0.0]]}
    assert pieces.likeness(same) == pieces.NOTHING
    learner = pieces.OwnTheorist(5, PARTS.split("+"), same)
    assert set(learner.pieces) == set(same)


@pytest.mark.parametrize("family", ["pathfinder", "theorist"])
def test_only_the_pathfinder_rewrites_what_is_done_at_places(family):
    state = evolve.fresh_state() | {"ground": "far", "start": f"{family}.hard"}
    made = evolve.planned(state, state["start"])
    places = {place for one in made["sets"] for place in one["pieces"]}
    assert bool(places & set(pieces.ROAMING)) == (family == "pathfinder") and made["ground"] == "far"


def test_a_pathfinder_told_to_stay_away_from_places_does_nothing_there(monkeypatch):
    """The two pieces of its errands, lived on a short far island: as they stand, and as "never"."""
    monkeypatch.setattr("island.moments.FAR_LAST", 1)
    monkeypatch.setattr("island.world.DAY", 1400)
    made, ways = [], []
    honest = moments.solved
    monkeypatch.setattr(moments, "solved", lambda agent, *rest: made.append(agent) or honest(agent, *rest))
    moment = grown(71040, "own.present-0.pathfinder.hard+hunger+out", "far")
    for told in ({}, {"errand": ["c", 0.0], "lay": ["c", 0.0]}):
        ways.append(went_on(moment, told))
    there = [sum(len(cases) for act, cases in agent.model.seen.items() if act not in VERBS) for agent in made]
    assert there[0] > 0 == there[1] and all(0 <= one["exams"][1] <= 1 for one in ways)


def test_what_is_proposed_is_well_formed_and_never_the_same_twice():
    made = evolve.planned(evolve.fresh_state(), BASE)
    names = [pieces.likeness(one["pieces"]) for one in made["sets"]]
    assert len(names) == evolve.TRIES + 1 == len(set(names))
    assert not any(pieces.faults(one["pieces"]) for one in made["sets"])
    assert made == evolve.planned(evolve.fresh_state(), BASE)


@pytest.fixture(autouse=True)
def short_nights(monkeypatch):
    monkeypatch.setattr("island.theory.LONG", 200)


@pytest.mark.parametrize("wrong", [{"nowhere": ["c", 1]}, {"ask": ["f", "stale"]},
                                   {"ask": ["open", ["c", 1], ["c", 1]]},
                                   {"ask": ["c", float("nan")]}, {"ask": "own"}, {"ask": []}])
def test_a_malformed_piece_is_refused(wrong):
    assert pieces.faults(wrong)
    with pytest.raises(ValueError):
        pieces.OwnTheorist(1, (), wrong)


def test_the_state_comes_back_from_its_file(tmp_path):
    state, path = evolve.fresh_state(), str(tmp_path / "state.json")
    evolve.write(state, path)
    assert evolve.read(path) == state
    made = evolve.planned(state, BASE)
    state = evolve.kept(state, made, lives_of(made, {}, random.Random(3)))
    evolve.write(state, path)
    assert evolve.read(path) == state


def lives_of(made, gains, dice):
    out = []
    for seed in range(made["islands"][0], made["islands"][1] + 1):
        for one in made["sets"]:
            for change in (True, False) if one.get("still") else (True,):
                share = 0.8 + gains.get(one["id"], 0.0) * change + dice.gauss(0, 0.02)
                out.append({"id": one["id"], "seed": seed, "change": change, "exams": {4: share, 5: share}})
    return out


def test_a_real_gain_becomes_ready_and_chance_does_not():
    dice, state = random.Random(1), evolve.fresh_state()
    good = evolve.planned(state, BASE)["sets"][3]["id"]
    for _ in range(5):
        made = evolve.planned(state, BASE)
        state = evolve.kept(state, made, lives_of(made, {good: 0.05}, dice))
    assert [one["id"] for one in state["sets"] if evolve.ready(one)] == [good]
    assert state["round"] == 5 and state["next_island"] == evolve.FIRST + 5 * evolve.ISLANDS
    assert evolve.report(state).count("yes") == 1
    assert [one["ready"] for one in state["rounds"]] == [0, 0, 1, 1, 1]
    assert state["rounds"][-1]["best"]["id"] == good and state["rounds"][0]["new"] == evolve.TRIES


def test_a_sure_but_small_gain_waits_for_its_children():
    def one(islands, mean, spread):
        return {"gain_islands": islands, "gain": islands * mean, "still_islands": islands, "still": 0.0,
                "gain_squares": (islands - 1) * spread**2 + islands * mean**2, "still_squares": 0.0}

    assert evolve.ready(one(96, 0.02, 0.05)) and not evolve.ready(one(96, 0.012, 0.05))
    assert not evolve.ready(one(400, 0.01, 0.05)) and not evolve.ready(one(48, 0.05, 0.05))


def test_places_where_changes_helped_are_rewritten_more_often():
    def one(place, gain):
        return {"pieces": {place: ["c", 1.0]}, "gain": gain, "gain_islands": 10}

    often = evolve.places_of("theorist.hard", [one("ask", 0.3), one("ask", 0.2), one("share", 0.0), one("share", -1.0)])
    assert often["ask"] > often["again"] > often["share"] > 0 and not set(often) & set(pieces.ROAMING)


def test_what_is_plainly_worse_or_changes_nothing_is_not_lived_twice():
    sets = [{"id": name, "still": name in ("present", "old")} for name in ("present", "old", "good", "bad", "dead")]
    share = {"present": 0.9, "old": 0.5, "good": 0.91, "bad": 0.8, "dead": 0.9}
    lives = [{"id": one["id"], "seed": seed, "change": True, "exams": {5: share[one["id"]]}}
             for one in sets for seed in (1, 2, 3)]
    assert [one["id"] for one in evolve.survivors(sets, lives, "law")] == ["present", "old", "good"]


def test_a_set_that_breaks_a_life_is_dropped_and_rounds_follow_one_another():
    state = evolve.fresh_state()
    made = evolve.planned(state, BASE)
    lives = lives_of(made, {}, random.Random(2))
    lives[2] = {"id": made["sets"][1]["id"], "seed": lives[2]["seed"], "change": True, "failed": "x"}
    after = evolve.kept(state, made, lives)
    assert made["sets"][1]["id"] not in {one["id"] for one in after["sets"]} and len(after["sets"]) == evolve.TRIES - 1
    with pytest.raises(ValueError):
        evolve.kept(after, made, lives)


def test_a_moment_goes_on_as_the_life_itself(monkeypatch):
    """A life that was kept in a file and taken up again is the life that was never interrupted."""
    monkeypatch.setattr("island.world.DAY", 60)
    assert DAY == 2400
    learner = "own.present-0.theorist." + PARTS
    moment = grown(71032, learner)
    one, two = went_on(moment, {}, last=5), went_on(moment, {}, last=5)
    whole = life("learner", 71032, "rule", days=5, day_steps=60, learner=learner)
    assert one["exams"] == two["exams"] == {day: whole["exams"][day]["all"] for day in one["exams"]}
    json.dumps(one)
    with pytest.raises(TimeoutError):
        went_on(moment, {}, limit=0.0)


def test_a_ready_rewriting_becomes_the_agent_only_by_the_rule(monkeypatch):
    """Put up, screened, confirmed, accepted; and refused when the rule says no. No life is lived here."""
    verdicts = iter([True, True, True, False])
    monkeypatch.setattr(succession, "compared", lambda lives, base, new: {
        "replaces": next(verdicts), "better": ["7 growth"], "worse": [], "missing": [], "shares": {}, "marks": {}})
    dice, state = random.Random(1), evolve.fresh_state()
    good = evolve.planned(state, BASE)["sets"][3]
    for _ in range(5):
        made = evolve.planned(state, BASE)
        state = evolve.kept(state, made, lives_of(made, {good["id"]: 0.05}, dice))
    screens = {"screens": [{"generation": 11, "islands": "1-2", "series": [], "candidates": []}]}
    passport = {"generation": 11, "core": "Alcor", "learner": BASE, "code": {"commit": "x", "files": ["a.py"]}}
    history = [{"generation": 11, "core": "Alcor", "learner": BASE}]

    def step(store, now="2027-01-03T00:00:00+00:00"):
        return succession.step(state, screens, store, passport, history, "c0de", now)

    first = step({})
    assert first["set"] == ("own12", good["pieces"]) and len(first["start"]) == 5
    assert all(re.fullmatch(r"[-a-z0-9 +,.=]+", one["plan"]) for one in first["start"])
    assert step({})["start"] == [] and not history[1:]  # the lives are awaited
    assert len(step({}, "2027-01-05T00:00:00+00:00")["start"]) == 5  # asked for once more, and only once
    assert step({}, "2027-01-08T00:00:00+00:00")["start"] == []
    lived = [{"seed": 210_001}]
    second = step({label: lived for label in state["up"]["series"]})
    assert state["up"]["stage"] == "confirm" and state["up"]["islands"] == [210_081, 210_160] and second["start"]
    assert passport["core"] == "Alcor"
    assert step({label: lived for label in state["up"]["series"]})["replaced"]
    assert passport["learner"] == f"own.own12-0.{BASE}" and passport["generation"] == 12
    assert history[-1]["core"] in set(succession.NAMES) - set(succession.rating.NAMES.values())
    assert "island/piecesets/own12.json" in passport["code"]["files"] and state["up"] is None
    assert step({}) == {"start": [], "set": None, "replaced": False}  # nothing measured beside the old agent counts now

    passport["learner"] = BASE  # the same rewriting, put up once more and refused in the confirmation
    step({})
    step({label: lived for label in state["up"]["series"]})
    step({label: lived for label in state["up"]["series"]})
    assert state["up"] is None and next(one for one in state["sets"] if one["id"] == good["id"])["refused"] == 13
    assert step({})["set"] is None
    results = [one.get("result", "")[:9] for one in screens["screens"][1:]]
    assert results == ["passed, t", "confirmed", "passed, t", "no succes"]
