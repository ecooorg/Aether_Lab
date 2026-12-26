"""Board messages, journal rows and comparison records: good ones pass, broken ones are refused."""

from __future__ import annotations

import copy

import pytest

from world.formats import FormatError, check, problems, schema

SHA = "a" * 40
WORLD = {"pack": "1", "language": "1", "board": "1"}


def message(kind: str, sender: str, body: dict, **more) -> dict:
    return {"id": "m-0000001", "session": 3, "from": sender, "kind": kind, "at_step": 10, "source": "own", "body": body,
            **more}


TO = {"to": "m-0000000"}
MESSAGES = [
    message("goal", "explorer", {"sequence": "A000045", "family": "f07", "forecast": 0.4, "reason": "progress"}),
    message("question", "solver", {"sequence": "A000045", "position": 13, "disagreeing": 4}),
    message("answer", "solver", {"sequence": "A000045", "program": "(add (a 1) (a 2))", "size": 3, "cost": 4.5,
                                 "steps": 99, "closeness": 1, "by_the_way": False}, **TO),
    message("answer", "solver", {"sequence": "A000045", "program": None, "size": 0, "cost": 0, "steps": 99,
                                 "closeness": 0.5, "by_the_way": False}, **TO),
    message("doubt", "critic", {"chance_wrong": 0.35, "rival": "(sub (prod 2) 1)"}, **TO),
    message("opinion", "critic", {"trust": "trusted"}, **TO),
    message("result", "world", {"verdict": "refuted", "first_wrong": 14, "reason": None}, **TO),
    message("piece", "dreamer", {"name": "double", "program": "(mul 2 p)", "solutions": ["A000045"], "size_saved": 12}),
    message("link", "dreamer", {"sequences": ["A000045", "A000032"], "difference": "start", "expected": "same rule"}),
    message("drive", "homeostat", {"boredom": 0.2, "tension": 0.1, "energy": 1, "curiosity": {"f01": 0.5},
                                   "from": "last"}),
    message("check", "world", {"source": "A000045", "target": "A000032", "program": "(sum x)", "stride": 1, "offset": 0,
                               "holds": True}),
    message("task", "world", {"program": "(mul n n)", "first": [], "solved": False, "answer": None}),
    message("idea", "dreamer", {"change": "a", "predicts": "b"}),
]
JOURNAL = {
    "schema": "world-journal@1", "kind": "session", "session": 1, "half": "genesis",
    "commits": {"genesis": SHA, "reverse": SHA, "lab": SHA}, "world": WORLD, "seed": 1, "budget": 100,
    "steps": {"explorer": 1, "solver": 2, "critic": 0, "dreamer": 0},
    "totals": {"goals": 1, "answers": 1, "matches": 0, "refuted": 1, "failed": 0, "questions": 0, "by_the_way": 0},
    "forecast_error": None, "board_sha256": "b" * 64, "note": "",
}
COMPARISON = {
    "schema": "world-comparison@1", "id": "cmp-0001", "question": "Does it help?", "change": "one thing",
    "source": "outside", "champion": SHA, "challenger": SHA, "other_half": SHA, "lab": SHA, "world": WORLD,
    "measure": "matches", "threshold": "5 of 5", "set": "tuning-a", "seeds": [1, 2, 3, 4, 5], "budget": 1,
    "sessions": 10, "pairs": [], "confirmation": None, "verdict": None, "lesson": "",
}


@pytest.mark.parametrize("one", MESSAGES, ids=lambda m: m["kind"])
def test_good_messages_pass_and_every_missing_or_extra_field_is_refused(one):
    check(one, "board-message")
    for name in one:
        with pytest.raises(FormatError):
            check({k: v for k, v in one.items() if k != name}, "board-message")
    for name in one["body"]:
        broken = copy.deepcopy(one)
        del broken["body"][name]
        with pytest.raises(FormatError):
            check(broken, "board-message")
        broken["body"][name] = object()
        with pytest.raises(FormatError):
            check(broken, "board-message")
    with pytest.raises(FormatError):
        check({**one, "hidden_terms": [1]}, "board-message")


def test_every_kind_is_covered():
    assert {m["kind"] for m in MESSAGES} == {
        option["properties"]["kind"]["const"] for option in schema("board-message")["oneOf"]}


@pytest.mark.parametrize(
    "change",
    [{"kind": "order"}, {"from": "critic"}, {"id": "m-1"}, {"at_step": -1}, {"at_step": True}, {"source": "model"},
     {"body": {"sequence": "A1", "family": "f07", "forecast": 0.4, "reason": "progress"}},
     {"body": {"sequence": "A000001", "family": "f07", "forecast": 1.4, "reason": "progress"}},
     {"body": {"sequence": "A000001", "family": "f07", "forecast": float("nan"), "reason": "progress"}}],
)
def test_wrong_values_are_refused(change):
    with pytest.raises(FormatError):
        check({**MESSAGES[0], **change}, "board-message")


def test_journal_and_comparison():
    check(JOURNAL, "journal-row")
    check(COMPARISON, "comparison")
    for name, good in (("journal-row", JOURNAL), ("comparison", COMPARISON)):
        for key in good:
            with pytest.raises(FormatError):
                check({k: v for k, v in good.items() if k != key}, name)
    with pytest.raises(FormatError):
        check({**COMPARISON, "seeds": [1, 2, 3]}, "comparison")
    with pytest.raises(FormatError):
        check([], "journal-row")


def test_a_keyword_that_is_not_understood_is_an_error():
    with pytest.raises(FormatError):
        problems(1, {"multipleOf": 2})
