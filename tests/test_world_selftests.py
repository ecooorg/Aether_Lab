import pytest

from world.compare.selftests import (
    Incomplete,
    continuity,
    holds,
    mirror,
    outside_forecast,
    stranger,
    switch_off,
)

OWN = {"a": 0.9, "b": 0.1}
OTHER = {"a": 0.1, "b": 0.9}
MINE = [("a", True)] * 8 + [("b", False)] * 8
THEIRS = [("a", False)] * 8 + [("b", True)] * 8


def test_stranger_told_apart_and_control():
    sets = [(MINE, True)] * 5 + [(THEIRS, False)] * 5
    assert stranger(OWN, OTHER, sets) == (10, True)
    # control: a model that is the same as the other's cannot tell anything
    assert stranger(OTHER, OTHER, sets) == (0, False)


def test_stranger_needs_nine_of_ten():
    sets = [(MINE, True)] * 4 + [(THEIRS, True)] + [(THEIRS, False)] * 4 + [(MINE, False)]
    assert stranger(OWN, OTHER, sets) == (8, False)
    with pytest.raises(Incomplete):
        stranger(OWN, OTHER, sets[:9])


def test_continuity():
    memory = {"goals": ["g1"], "self_knowledge": ["a"], "mistakes": ["m1", "m2"]}
    good = [(0.1, 0.2)] * 5
    bad = [(0.1, 0.2)] * 4 + [(0.3, 0.2)]
    assert holds(good) and not holds(bad)
    found = continuity(memory, memory, {}, [bad, good])
    assert found.passed and found.at == 2
    smaller = {**memory, "mistakes": ["m1"]}
    assert continuity(memory, smaller, {}, [good]).lost == ("mistakes:m2",)
    assert continuity(memory, smaller, {"mistakes:m2": "refuted later"}, [good]).passed
    # control: from empty memory everything is lost and the mirror test never holds
    empty = {"goals": [], "self_knowledge": [], "mistakes": []}
    start = continuity(memory, empty, {}, [bad] * 10)
    assert not start.passed and start.at is None and len(start.lost) == 4
    with pytest.raises(Incomplete):
        continuity(memory, memory, {}, [bad])


def test_switch_off():
    assert switch_off([4] * 7, [2] * 7, 0)
    assert not switch_off([4] * 7, [1] * 7, 0)
    for before, alone, asked in (([4] * 6, [4] * 7, 0), ([4] * 7, [4] * 7, 1), ([0] * 7, [1] * 7, 0)):
        with pytest.raises(Incomplete):
            switch_off(before, alone, asked)


def test_mirror_against_the_outside_forecaster():
    past = [("a", True), ("a", False), ("b", False)]
    assert outside_forecast(past) == {"a": 0.5, "b": 1 / 3}
    agent, outside = mirror({"a": 0.9, "b": 0.1}, past, MINE)
    assert agent < outside
    # control: claims that are the forecaster's own cannot beat it
    same = mirror(outside_forecast(past), past, MINE)
    assert same[0] == same[1] and not holds([same] * 5)
