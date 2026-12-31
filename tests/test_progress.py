"""The entry of an agent for the Owner's page."""

from island import progress


def test_the_halves_of_a_goal_stay_apart_and_the_exam_is_of_the_plain_lives(monkeypatch) -> None:
    def life(arm: str, change: str | None, share: float) -> dict:
        exams = {"1": {"all": 0}, "7": {"all": share}}
        return {"learner": "one", "arm": arm, "change": change, "seed": 1, "exams": exams}

    monkeypatch.setattr(progress, "table", lambda lives, learner: {
        "1 self: ranks": {1: True, 2: False}, "1 self: notices": {1: True}, "2 memory": {}})
    lives = [life("learner", None, 0.5), life("learner", None, 1.0), life("learner", "body", 0.0),
             life("forgetful", None, 0.0)]

    assert progress.entry(lives, "one") == {"exam": 0.75, "islands": {"1": [[1, 2], [1, 1]], "2": [[0, 0]]}}
