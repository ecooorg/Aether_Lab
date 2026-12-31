from pathlib import Path

import agent
from island.run import raised_by

ROOT = Path(__file__).parent.parent


def test_the_passport_names_an_agent_that_can_be_raised() -> None:
    told = agent.passport()
    assert agent.resolve("aether") == told["learner"] and agent.resolve("third") == "third"
    assert raised_by(told["learner"])(1) is not None


def test_its_files_exist_and_the_exam_is_not_among_them() -> None:
    told = agent.passport()
    files = told["code"]["files"] + told["settings"]
    assert all((ROOT / f).is_file() for f in files)
    assert not {Path(f).name for f in files} & {"judge.py", "world.py", "physics.py", "run.py", "generation.py"}


def test_the_history_ends_with_the_agent_of_the_passport() -> None:
    import json

    last = json.loads((agent.HOME / "history.json").read_text(encoding="utf-8"))[-1]
    told = agent.passport()
    assert (last["generation"], last["core"], last["learner"]) == (told["generation"], told["core"], told["learner"])


def test_an_island_with_no_day_one_task_does_not_stop_the_count() -> None:
    from island import rating

    def life(day1: float | None) -> dict:
        return {"exams": {"7": {"day1_laws": day1, "unseen": 0.5, "all": 0.5}}, "noticed_at": None, "changed_at": 0,
                "found": [], "undone_on_days": []}

    other = life(0.5)
    assert rating.rest(life(None), other, life(None), other, other, other, other)[1][0] is None
    assert rating.rest(life(None), other, other, other, other, other, other)[1][0] is False
