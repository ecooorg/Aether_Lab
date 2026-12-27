"""Recurrences with coefficients that are polynomials in n: found, written as programs and going on rightly."""

from math import comb, factorial

import pytest

from world.language import engine


def motzkin(count: int) -> list[int]:
    a = [1, 1]
    for n in range(2, count):
        a.append(((2 * n + 1) * a[-1] + (3 * n - 3) * a[-2]) // (n + 2))
    return a


ROWS = {
    "factorials": [factorial(n) for n in range(18)],
    "central binomials": [comb(2 * n, n) for n in range(18)],
    "derangements": [1, 0, 1, 2, 9, 44, 265, 1854, 14833, 133496, 1334961, 14684570, 176214841,
                     2290792932, 32071101049],
    "motzkin": motzkin(18),
}


@pytest.mark.parametrize("name", ROWS)
def test_a_rule_is_found_and_goes_on(name):
    terms = ROWS[name][:15]
    found, steps = engine.polynomial_recurrences([terms[:12]], budget=10**6)
    assert steps > 0 and len(found[0]) == 1
    assert list(engine.evaluate(found[0][0], 15, terms[:2]).values) == terms


def test_nothing_is_claimed_for_primes_or_without_budget():
    primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37]
    assert engine.polynomial_recurrences([primes], budget=10**6)[0] == [[]]
    assert engine.polynomial_recurrences([ROWS["factorials"][:12]], budget=10)[0] == [[]]
