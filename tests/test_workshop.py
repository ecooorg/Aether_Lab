"""The workshop finds a better formula where there is one, and keeps the present one where there is none."""

import random

import pytest

np = pytest.importorskip("numpy")

from island import workshop as shop  # noqa: E402


def records(telling: bool, islands: int = 24) -> list:
    """Exams in which the present sign says nothing; with `telling` another sign says which step comes true."""
    dice, out = random.Random(3), []
    for island in range(islands):
        tasks = []
        for _ in range(20):
            good = dice.random() < 0.7
            signs = [dice.random() for _ in shop.SIGNS]
            signs[shop.SIGNS.index("agree")] = float(good) if telling else dice.random()
            tasks.append({"solved": good, "plan": True, "steps": [signs]})
        out.append({"island": island, "day": 1, "tasks": tasks})
    return out


def test_it_finds_the_sign_that_tells():
    told = shop.rewritten(shop.PRESENT["believe"], records(True), lines=1, rounds=8)
    assert told["after"] > 0.95 and told["gain"] > 0.3 and "agree" in str(told["kept"])


def test_where_nothing_tells_the_look_at_the_end_shows_no_gain():
    told = shop.rewritten(shop.PRESENT["believe"], records(False), lines=1, rounds=8)
    assert told["gain"] < 4 * told["error"] + 0.05


def test_islands_are_never_shared_between_the_parts():
    made = [{"island": n % 12, "day": n, "tasks": [
        {"solved": k > 0, "plan": True, "steps": [[float(n % 12)] * len(shop.SIGNS)]} for k in range(3)]}
        for n in range(48)]
    seen = [set(part.signs["told"]) for part in shop.parts(made)]
    assert not seen[0] & seen[1] and not seen[1] & seen[2] and not seen[0] & seen[2]
    assert all(shop.size(shop.drawn(random.Random(n))) <= 40 for n in range(50))
