import datetime
import json
import re
import subprocess
import sys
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


def made(agent, four, five, held=40):
    return {"agent": agent, "exam": 0.9, "islands": {"3": [[held, 40]], "4": [[four, 40]], "5": [[five, 40]]}}


def row(generation, learner, date="2026-12-30"):
    return {"generation": generation, "core": learner.upper(), "learner": learner, "date": date}


def test_the_focus_names_the_largest_gap_first_and_what_a_copy_did_for_it():
    book = {"days": {"2026-12-29": {"result": made("a", 31, 28)}, "2026-12-30": {"result": made("b", 26, 32)}},
            "screens": {"gen5": {"agent": "b", "copies": [
                {"learner": "c", "replaces": False, "moved": {"4": -2, "5": 1}},
                {"learner": "d", "replaces": False, "moved": {"4": 0, "5": 3}}]}}}
    told = days.focus(book, days.now(days.agents(book, [row(0, "b")])))
    assert told["reached"] == [3]
    assert [(g["goal"], g["short"], g["best_copy"]) for g in told["gaps"]] == [(4, 10, 0), (5, 4, 3)]
    assert told["gaps"][0]["was"] == {"day": "2026-12-29", "share": 0.775}
    assert "was" not in told["gaps"][1]
    assert (told["copies"], told["rounds"], told["replaced"]) == (2, 1, 0)


def replaced():
    won = {"islands": 160, "before": {"exam": 0.9, "islands": {"4": [[100, 160]]}},
           "after": {"exam": 1.0, "islands": {"4": [[150, 160]]}}, "shares": {"exam, day 7": [0.9, 1.0]}}
    return {"days": {"2026-12-30": {"result": made("b", 26, 32)}},
            "screens": {"gen6": {"agent": "b", "copies": [
                {"learner": "c", "replaces": True, "moved": {}, "won": won}]}}}


def test_a_new_agent_is_told_at_once_beside_the_one_before_on_the_same_islands():
    book, history = replaced(), [row(0, "b"), row(6, "c", "2026-12-31")]
    told = days.now(days.agents(book, history))
    assert (told["name"], told["from"], told["of"], told["exam"]) == ("C", "replacement", 160, 1.0)
    assert told["before"] == {"name": "B", "exam": 0.9, "islands": {"4": [[100, 160]]}}
    assert days.focus(book, told)["gaps"] == []  # nothing of the agent before is left in the focus

    book["days"]["2026-12-31"] = {"result": made("c", 39, 40)}
    told = days.now(days.agents(book, history))
    assert (told["from"], told["of"], told["before"]["islands"]["4"]) == ("daily", 40, [[26, 40]])


def test_an_agent_without_any_number_is_named_and_the_numbers_of_another_are_not_lent_to_it():
    book = {"days": {"2026-12-30": {"result": made("b", 26, 32)}}}
    told = days.now(days.agents(book, [row(0, "b"), row(6, "c")]))
    assert told["name"] == "C" and "islands" not in told and days.focus(book, told) is None


def test_the_record_follows_the_passport():
    """Whoever replaces the agent runs `python -m island.days refresh` in the same commit."""
    book = json.loads(days.PATH.read_text(encoding="utf-8"))
    told = json.loads(days.PASSPORT.read_text(encoding="utf-8"))
    assert (book["now"]["learner"], book["now"]["name"], book["now"]["generation"]) == (
        told["learner"], told["core"], told["generation"])
    assert book["agents"][-1]["learner"] == told["learner"]
    assert book["focus"] is None or book["focus"]["agent"] == told["core"]


def test_an_unchanged_agent_is_not_lived_again_and_keeps_its_numbers(monkeypatch):
    monkeypatch.setattr(days, "base", lambda: "b")
    monkeypatch.setattr(days, "digest", lambda: "0123abcd")
    book = {"days": {}}
    assert days.due(book, "2026-12-30", night=False)["label"] == "day-2026-12-30-0123abcd"
    book["days"]["2026-12-30"] = {"result": {**made("b", 26, 32), "digest": "0123abcd"}}
    assert days.due(book, "2026-12-31", night=True) is None
    days.refresh(book, "2026-12-31")
    assert book["days"]["2026-12-31"]["result"]["lived"] == "2026-12-30"
    monkeypatch.setattr(days, "digest", lambda: "ffffffff")  # its code has changed: at night it is measured again
    assert days.due(book, "2026-12-31", night=False) is None
    assert days.due(book, "2026-12-31", night=True)["label"].endswith("ffffffff")


def test_a_series_that_nobody_counted_is_found_by_the_next_run(tmp_path, monkeypatch):
    monkeypatch.setattr(days, "base", lambda: "b")
    for label, run in (("quick-x", 5), ("quick-y", 7), ("old", 1)):
        (tmp_path / f"{label}-{run}").mkdir()
        (tmp_path / f"{label}-{run}" / "lives.json.gz").write_bytes(json.dumps([life("c")]).encode())
    book = {"days": {"2026-12-30": {"work": {"runs": ["3"], "lives": 1, "candidates": []}}}}
    assert days.count(book, tmp_path, "2026-12-31") == ["quick-x", "quick-y"]
    assert days.count(book, tmp_path, "2026-12-31") == []
    assert book["days"]["2026-12-31"]["work"]["lives"] == 2


def test_the_label_of_a_measurement_is_taken_by_the_island_workflow_and_read_back():
    label = days.due({"days": {}}, "2026-12-30", night=False)["label"]
    assert re.fullmatch(r"[a-z0-9-]+", label) and days.DAILY.fullmatch(label)[1] == "2026-12-30"


def test_a_new_rule_of_reading_is_no_progress_of_an_agent_that_did_not_change(monkeypatch):
    monkeypatch.setattr(days, "base", lambda: "x")
    book = {"days": {"2026-12-30": {"result": made("b", 26, 32)}, "2026-12-31": {"result": made("b", 37, 32)}}}
    days.refresh(book, "2026-12-31")
    assert book["days"]["2026-12-30"]["result"]["islands"]["4"] == [[37, 40]]


def test_lives_leave_machines_free_for_the_checks_and_the_owners_page():
    """On 2.1.2027 a new version of the page waited behind a series that held all 20 machines."""
    workflow = (ROOT / ".github" / "workflows" / "island.yml").read_text(encoding="utf-8")
    assert '^([1-9]|1[0-2])$' in workflow and "lane=$((PARTS > 6 ? 0 : 6))" in workflow
    lane = r"group: island-lane-\$\{\{ matrix\.%s \}\}\n\s+cancel-in-progress: false\n\s+queue: max"
    assert re.search(lane % "lane", workflow)
    evolve = (ROOT / ".github" / "workflows" / "evolve.yml").read_text(encoding="utf-8")
    assert re.search(lane % "lane", evolve) and "range(6) | {part: ., lane: (. + $lane)}" in evolve


def test_lives_can_be_kept_and_counted_on_a_machine_without_numpy():
    """On 2.1.2027 a series was lived and not kept: its last job could not load the agent's new code."""
    without = "import sys; sys.modules['numpy'] = None; import island.trial, island.days, island.report"
    subprocess.run([sys.executable, "-c", without], cwd=ROOT, check=True)
