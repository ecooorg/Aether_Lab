"""Rewritten pieces of the agent: unchanged they change nothing, and a round counts what each set gained."""

import json
import random

import pytest

pytest.importorskip("numpy")

from island import evolve, pieces  # noqa: E402
from island.moments import grown, went_on  # noqa: E402
from island.run import life  # noqa: E402
from island.world import DAY  # noqa: E402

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


def test_what_is_proposed_is_well_formed_and_never_the_same_twice():
    made = evolve.planned(evolve.fresh_state())
    names = [pieces.likeness(one["pieces"]) for one in made["sets"]]
    assert len(names) == evolve.TRIES + 1 == len(set(names))
    assert not any(pieces.faults(one["pieces"]) for one in made["sets"])
    assert made == evolve.planned(evolve.fresh_state())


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
    made = evolve.planned(state)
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
    good = evolve.planned(state)["sets"][3]["id"]
    for _ in range(5):
        made = evolve.planned(state)
        state = evolve.kept(state, made, lives_of(made, {good: 0.05}, dice))
    assert [one["id"] for one in state["sets"] if evolve.ready(one)] == [good]
    assert state["round"] == 5 and state["next_island"] == evolve.FIRST + 5 * evolve.ISLANDS
    assert evolve.report(state).count("yes") == 1


def test_a_set_that_breaks_a_life_is_dropped_and_rounds_follow_one_another():
    state = evolve.fresh_state()
    made = evolve.planned(state)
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
