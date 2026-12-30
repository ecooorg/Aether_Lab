"""The judge of the far island: the bars, and the lives it refuses."""

import pytest

from island import far_judge
from island.run import raised_by


def lives(arm, share, found=("kiln", "tan"), learner="voyager"):
    exam = {part: share for part in ("all", "A", "B", "C", "stale", "smelt", "steep")}
    return [{"island": "far", "arm": arm, "seed": seed, "change": None, "learner": learner, "found": list(found),
             "exams": {"7": dict(exam)}} for seed in far_judge.SEEDS]


def test_a_learner_over_the_bars_holds_both_goals():
    out = far_judge.marks(lives("learner", 0.8) + lives("forgetful", 0.2, ()) + lives("told", 1.0))
    assert out["goals"] == {"2 Memory": True, "6 Discovery": True}
    assert all(bar["holds"] for bar in out["ceiling"].values())


def test_each_bar_can_fail():
    near = far_judge.marks(lives("learner", 0.8) + lives("forgetful", 0.6))["bars"]
    assert not near["memory"]["holds"] and not near["out of date"]["holds"]  # not far enough above forgetting
    low = far_judge.marks(lives("learner", 0.45) + lives("forgetful", 0.1))["bars"]
    assert not any(bar["holds"] for bar in low.values())


def test_discovery_needs_the_places_on_fourteen_islands():
    learner = lives("learner", 0.8)
    for life in learner[:3]:
        life["found"] = ["kiln"]
    out = far_judge.marks(learner + lives("forgetful", 0.2))
    assert out["bars"]["discovery"]["islands with kiln and bog"] == 13 and not out["goals"]["6 Discovery"]


def test_it_takes_only_the_judged_islands_and_one_learner():
    with pytest.raises(ValueError):
        far_judge.marks(lives("learner", 0.8)[1:] + lives("forgetful", 0.2))
    with pytest.raises(ValueError):
        far_judge.marks(lives("learner", 0.8) + lives("forgetful", 0.2, learner="second"))


def test_the_judged_name_is_the_frozen_switches():
    assert raised_by("voyager")(1).parts == frozenset(
        ("hard", "hunger", "hindsight", "rested", "unstuck", "recheck", "revise", "stirred", "out"))
