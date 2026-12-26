"""Pack 3, the ladder of made tasks: what a task is, and a build that repeats itself."""

from __future__ import annotations

import json

import pytest

from world.compare import versions
from world.pack import ladder

SETS = {"practice": 6, "probe": 1, "tuning-a": 2, "tuning-b": 1, "tuning-c": 1, "final": 2}


@pytest.fixture
def small(monkeypatch):
    monkeypatch.setattr(ladder, "BATCH", 40)
    monkeypatch.setattr(ladder, "B0_STEPS", 5_000_000)


def rows(files):
    return [json.loads(line) for part in ("practice", "tuning", "final")
            for line in files[f"{part}.jsonl"].decode().splitlines()]


def test_a_task_is_computed_by_a_program_of_the_language():
    squares = ("mul", "n", "n")
    assert ladder.terms_of(squares)[:4] == [0, 1, 4, 9]
    assert ladder.terms_of(2) is None  # too few different terms
    assert ladder.earlier(("add", ("a", 1), ("a", 2))) == 2 and ladder.earlier(squares) == 0
    bases, operands = ladder.short_programs()
    program = ladder.make(3, 1, bases, operands)
    assert program == ladder.make(3, 1, bases, operands) != ladder.make(3, 2, bases, operands)


def test_small_ladder(small, monkeypatch):
    monkeypatch.setattr(ladder, "family", lambda terms, table: "f01")
    files = ladder.build({}, set(), SETS)
    assert files == ladder.build({}, set(), SETS)
    made = rows(files)
    assert len(made) == len(ladder.RUNGS) * sum(SETS.values())
    assert len({row["id"] for row in made}) == len(made) and all(row["id"] >= "A900000" for row in made)
    assert len({tuple(row["terms"][:12]) for row in made}) == len(made)  # no task twice, so no exam task is practised
    for rung in ladder.RUNGS:
        assert {use: sum(r["rung"] == rung and r["use"] == use for r in made) for use in SETS} == SETS
    assert not ladder.solved_by_plain_search([r["terms"] for r in made if r["rung"] > 1])


def test_tasks_like_taken_sequences_are_left_out(small):
    first = ladder.tasks_of(1, 3, set())
    again = ladder.tasks_of(1, 3, ladder.stretches(first[:1]))
    assert first[0] not in again and again[0] == first[1]


def test_the_ladder_has_no_planted_cases(tmp_path):
    (tmp_path / "manifest.json").write_text('{"pack": "3"}')
    assert versions.cases_of(tmp_path / "nothing", tmp_path) == []
