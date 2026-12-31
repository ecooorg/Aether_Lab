import datetime
import json
import re
from pathlib import Path

import pytest

from island import control, days, proposer
from island.trial import numbers

ROOT = Path(__file__).resolve().parents[1]


def life(learner="ideas.a", arm="learner", seed=1, **more):
    return {"learner": learner, "arm": arm, "seed": seed, "change": None, **more}


def test_a_series_is_counted_once_and_the_agent_is_no_candidate():
    book = {"days": {}}
    lives = [life(), life("ideas.a+b"), life("ideas.a+b", seed=2), life("ideas.c", failed="x")]
    days.work(book, "2026-12-31", "7", lives, "ideas.a")
    days.work(book, "2027-01-01", "7", lives, "ideas.a")
    assert book["days"] == {"2026-12-31": {"work": {"runs": ["7"], "lives": 3, "candidates": ["ideas.a+b"]}}}


def test_the_plan_is_taken_by_the_island_workflow():
    told = days.plan(days.base())
    workflow = (ROOT / ".github" / "workflows" / "island.yml").read_text(encoding="utf-8")
    allowed = re.search(r'"\$PLAN" =~ \^(\[.+?\])\+\$', workflow).group(1).replace("\\ ", " ").replace("\\+", "+")
    assert re.fullmatch(allowed + "+", told)
    assert len(numbers(days.SEEDS)) == 40


def test_the_day_is_the_owners():
    late = datetime.datetime(2026, 12, 31, 23, 30, tzinfo=datetime.UTC)
    assert days.today(late) == "2027-01-01"


def test_nothing_is_chosen_from_the_control_islands():
    assert control.closed([life(seed=1)]) == [life(seed=1)]
    with pytest.raises(ValueError):
        control.closed([life(seed=1), life(seed=62040)])
    screens = json.loads((ROOT / "island" / "generations.json").read_text(encoding="utf-8"))["screens"]
    assert not any(set(numbers(s["islands"])) & set(numbers(control.SEEDS)) for s in screens)


def test_a_proposed_change_cannot_ask_which_island_it_is_on():
    source = "class Change:\n    def look(self):\n        return self.seed\n"
    assert "reaches for .seed" in proposer.check(source)


def test_the_focus_names_the_largest_gap_first_and_what_a_copy_did_for_it():
    def made(agent, four, five):
        return {"agent": agent, "islands": {"3": [[40, 40]], "4": [[four, 40]], "5": [[five, 40]]}}

    book = {"days": {"2026-12-29": {"result": made("a", 31, 28)}, "2026-12-30": {"result": made("b", 26, 32)}},
            "screens": {"gen5": {"agent": "b", "copies": [
                {"learner": "c", "replaces": False, "moved": {"4": -2, "5": 1}},
                {"learner": "d", "replaces": False, "moved": {"4": 0, "5": 3}}]}}}
    told = days.focus(book)
    assert told["reached"] == [3]
    assert [(g["goal"], g["short"], g["best_copy"]) for g in told["gaps"]] == [(4, 10, 0), (5, 4, 3)]
    assert told["gaps"][0]["was"] == {"day": "2026-12-29", "share": 0.775}
    assert "was" not in told["gaps"][1]
    assert (told["copies"], told["rounds"], told["replaced"]) == (2, 1, 0)
