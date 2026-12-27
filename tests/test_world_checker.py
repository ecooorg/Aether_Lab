"""The judge: verdicts, questions, closed totals and four hundred planted cases."""

from __future__ import annotations

import random

import pytest

from world.checker import Checker, Refused, Verdict, judge, planted
from world.language import Failure, engine, read, write
from world.pack.load import Entry
from world.pack.load import manifest as published

SQUARES = Entry("A000001", "practice", "f01", tuple(n * n for n in range(30)))
LATE = Entry("A000002", "practice", "f01", tuple(n * n + (n > 20) for n in range(30)))
HIDDEN = Entry("A000003", "tuning-a", "f02", tuple(2 * n for n in range(30)))


def test_verdicts():
    assert judge(read("(mul n n)"), SQUARES.terms) == Verdict("match")
    assert judge(read("(mul n n)"), LATE.terms) == Verdict("refuted", 21)
    assert judge(read("(div 1 n)"), SQUARES.terms) == Verdict("failed", 0, "zero_division")
    assert judge(read("(if n (add (a 1) (sub (mul 2 n) 1)) (first 0))"), SQUARES.terms) == Verdict("match")
    assert judge(read("(piece square n)"), SQUARES.terms, {"square": ("mul", "p", "p")}) == Verdict("match")


def test_only_shown_terms_and_three_questions():
    judge_ = Checker([SQUARES, LATE], open_verdicts=True)
    assert judge_.shown()["A000001"] == SQUARES.terms[:12]
    assert [judge_.ask("A000001", place) for place in (14, 12, 13)] == [196, 144, 169]
    for place in (12, 11, 15, -1, 20, True):
        with pytest.raises(Refused):
            judge_.ask("A000001", place)
    with pytest.raises(Refused):
        judge_.ask("A000003", 12)
    assert judge_.answer("A000001", "(mul n n)") == Verdict("match")
    assert judge_.answer("A000002", "(mul n n)") == Verdict("refuted", 21)
    with pytest.raises(Refused):
        judge_.answer("A000001", "(mul n n)")
    with pytest.raises(Refused):
        judge_.ask("A000002", 12)
    assert judge_.totals() == {"sequences": 2, "answers": 2, "match": 1, "refuted": 1, "failed": 0, "questions": 3}


def test_tuning_answers_get_no_verdict():
    with pytest.raises(Refused):
        Checker([HIDDEN], open_verdicts=True)
    judge_ = Checker([HIDDEN], open_verdicts=False)
    assert judge_.answer("A000003", "(mul 2 n)") is None
    assert judge_.totals()["match"] == 1


def test_a_text_that_is_no_program_is_refused_and_does_not_count():
    judge_ = Checker([SQUARES], open_verdicts=True)
    with pytest.raises(Refused):
        judge_.answer("A000001", "import os")
    assert judge_.totals()["answers"] == 0
    assert judge_.answer("A000001", "n").verdict == "refuted"


def test_a_disagreement_of_the_interpreters_stops_everything(monkeypatch):
    broken = type("Broken", (), {"first_wrong": lambda self, terms: 3})
    monkeypatch.setattr("world.checker.reference.evaluate", lambda *a, **k: broken())
    with pytest.raises(RuntimeError):
        judge(read("(mul n n)"), SQUARES.terms)


def planted_world(seed: int) -> tuple[dict[str, Entry], list[tuple[str, object]]]:
    """Sequences made by known programs; every second one leaves its program at a random hidden position."""
    rng = random.Random(seed)
    shapes = ["(mul n n)", "(sum (mul n n))", "(if n (add (mul 2 (a 1)) 1) (first 0))", "(mod (mul n n) (add 1 {}))",
              "(add (mul n {}) (div n 2))", "(if n (if (sub n 1) (add (a 1) (a 2)) (first 1)) (first 0))"]
    entries, candidates = {}, []
    for k in range(1, 901):
        text = rng.choice(shapes).format(rng.choice(["2", "(add 2 n)", "(mul 2 2)"]))
        start = (rng.randint(1, 9), rng.randint(1, 9))
        terms = [v for v in engine.evaluate(read(text), 34, start).values if not isinstance(v, Failure)]
        if k % 2:
            place = rng.randrange(12, len(terms))
            terms[place] += rng.choice([-1, 1])
        name = f"A{k:06d}"
        entries[name] = Entry(name, "practice", "f01", tuple(terms))
        candidates.append((name, read(text)))
    return entries, candidates


def test_four_hundred_planted_cases_are_judged_correctly():
    entries, candidates = planted_world(7)
    cases = planted.collect(entries.values(), candidates)
    assert sum(case["first_wrong"] is None for case in cases) == 200 and len(cases) == 400
    assert planted.failures(cases, entries) == []
    changed = dict(cases[0], first_wrong=None)
    assert planted.failures([changed], entries)


def test_longer_recurrences_are_solved_from_the_shown_terms():
    rng = random.Random(4)
    starts, further = [], []
    while len(starts) < 200:
        order, constant = rng.randint(3, 5), rng.choice([0, 0, rng.randint(-9, 9)])
        weights = [rng.randint(-2, 2) for _ in range(order)]
        terms = [rng.randint(-5, 5) for _ in range(order)]
        for n in range(order, 15):
            terms.append(sum(w * terms[n - 1 - back] for back, w in enumerate(weights)) + constant)
        if max(map(abs, terms)) <= 10**12:
            starts.append(terms[:12])
            further.append(terms)
    found, steps = engine.longer_recurrences(starts, budget=10**9)
    assert 0 < steps < 1500 * len(starts)
    right = 0
    for start, terms, programs in zip(starts, further, found, strict=True):
        for program in programs:
            assert read(write(program)) == program
            made = list(engine.evaluate(program, 15, start).values)
            assert made[:12] == start
            right += made == terms
    assert right > 180  # a rule of five weights and a constant has few equations to prove itself
    sure, _ = engine.longer_recurrences(starts, budget=10**9, spare=2)
    assert 0 < sum(map(bool, sure)) <= sum(map(bool, found))
    assert all("(a 6)" not in write(p) for programs in sure for p in programs)  # six weights leave nothing spare
    fewer, used = engine.longer_recurrences(starts, budget=steps // 2)
    assert used <= steps // 2 and sum(map(bool, fewer)) < sum(map(bool, found))
    assert engine.longer_recurrences([[2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37]], budget=10**9)[0] == [[]]


def test_recurrences_are_true_programs():
    rng = random.Random(3)
    starts = []
    for _ in range(300):
        p, q, r, s = rng.randint(-3, 3), rng.randint(-3, 3), rng.randint(-20, 20), rng.randint(-20, 20)
        terms = [rng.randint(-5, 5), rng.randint(-5, 5)]
        for n in range(2, 12):
            terms.append(p * terms[-1] + q * terms[-2] + r * n + s)
        starts.append(terms)
    found, steps = engine.recurrences(starts, budget=10**9)
    assert steps > 0 and all(found)
    for start, programs in zip(starts, found, strict=True):
        for program in programs:
            assert read(write(program)) == program
            assert list(engine.evaluate(program, 12, start[:2]).values) == start
    fewer, used = engine.recurrences(starts, budget=steps // 2)
    assert used <= steps // 2 and sum(map(bool, fewer)) < 300


def test_the_published_manifest_has_the_agreed_rules():
    rules = published()["rules"]
    assert (rules["shown"], rules["extra"], rules["least"]) == (12, 3, 24)
