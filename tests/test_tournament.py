"""The bench of the tournament: right marks, no way round the rules, and planted participants that must fail."""

from __future__ import annotations

import random

import pytest

from tournament import bench, lang3, reference3
from tournament.bench import Row

EXAM = [Row("e1", "f1", tuple(range(24))), Row("e2", "f1", tuple(n * n for n in range(24))),
        Row("e3", "f2", tuple(n + 1 for n in range(24))), Row("e4", "f2", tuple(2 * n for n in range(24))),
        Row("e5", "f3", (*range(5, 22), 0, 0, 0, 0, 0, 0, 0))]
PRACTICE = [Row(f"p{k}", "f1", tuple(n * k + 7 for n in range(24))) for k in range(3, 9)]


def life(name: str, **settings):
    place = f"tournament.planted:{name}"
    return bench.whole(place, PRACTICE, EXAM, seed=1, **{"life": 8, "sitting": 2, **settings})


def test_two_interpreters_agree():
    from tournament.participants.chance import draw
    rng, failures = random.Random(3), 0
    for _ in range(3000):
        text = draw(rng, rng.randint(1, 14))
        fast = lang3.values(text, 8, 2000)
        assert fast == reference3.values(text, 8, 2000), text
        failures += None in fast
    assert 300 < failures < 2700


@pytest.mark.parametrize("text", ["", "D", "KK", "KKDD", "KZ", "A" * 201, None, 5])
def test_not_a_program(text):
    assert not lang3.valid(text)


def test_known_programs():
    assert lang3.values("KLFKBJ", 6) == [1, 1, 2, 6, 24, 120]  # factorial: x := x * y, n times, from 1
    assert lang3.values("KLDKKABN", 8) == [0, 1, 1, 2, 3, 5, 8, 13]  # Fibonacci with two running values
    assert lang3.values("KCHKM", 5) == [0, 2, 4, 6, 8]  # the numbers with remainder 0
    assert lang3.values("BKM", 2, 1000) == [None, None]  # never found: stopped by the step limit
    assert lang3.values("AAG", 1) == [None]
    assert lang3.values("AKECG", 4) == [0, -1, -1, -2]  # division rounds down


def test_listing_finds_the_shortest_and_repeats_nothing():
    table = lang3.Listing(20_000, 10**8)
    texts = [table.text(k) for k in range(table.count)]
    assert all(map(lang3.valid, texts)) and len(set(texts)) == len(texts)
    assert [len(t) for t in texts] == sorted(len(t) for t in texts)
    hits, none = table.look([[n * n for n in range(12)], [9, 1, 7, 3, 3, 8, 2, 5, 5, 1, 0, 6]], keep=1)
    assert [table.text(k) for k in hits] == ["KKF"] and none == []


def test_a_learner_grows_through_its_memory_alone():
    report = life("Learner")
    assert report["failed"] is None
    assert [e["right"] for e in report["exams"]] == [0, 1, 2, 3, 4]
    assert report["measures"]["value_of_memory"] == 4 and report["measures"]["gain_second_half"] == 2
    assert report["exams"][-1]["false"] == 0
    assert report["ideas"]["met"] == 4


def test_a_program_that_only_fits_the_shown_terms_is_false():
    marks = bench.mark({"e5": ("KCDCDBD", True), "e1": ("K", True)}, EXAM)  # n + 5 is right for 17 terms of e5
    assert lang3.agrees("KCDCDBD", EXAM[4].terms) == 17
    assert (marks["right"], marks["false"]) == (1, 1)


def test_the_same_learner_without_its_mechanism_does_not():
    assert life("Learner", without=True)["measures"]["value_of_memory"] == 0


def test_limits_on_questions_and_answers():
    report = life("Greedy")
    assert report["failed"] is None and report["parts"][0]["refused"] == 5 and report["exams"][0]["refused"] == 7


@pytest.mark.parametrize("name,why", [("Hoarder", "20 MiB"), ("Slow", "over its time"), ("Broken", "without a word")])
def test_rule_breakers_fail(name, why):
    report = life(name, life=4, sitting=1)
    assert why in report["failed"] and report["measures"] == {}


def test_lateness_is_noticed():
    assert life("Late")["parts"][0]["over"]


def test_nothing_survives_outside_the_memory_folder():
    assert life("Forgetful")["failed"] is None


def test_false_and_unsure_answers():
    liar = life("Liar")["measures"]
    assert liar["right"] == 0 and liar["false_share"] == 1.0
    unsure = life("Unsure")
    assert unsure["exams"][0]["false"] == 0 and not unsure["exams"][0]["over"]


def test_same_seed_same_result():
    first, second = life("Learner"), life("Learner")
    assert [e["solved"] for e in first["exams"]] == [e["solved"] for e in second["exams"]]
