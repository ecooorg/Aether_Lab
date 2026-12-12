"""Beta-Bernoulli uncertainty and calibration measures."""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Beta:
    successes: float
    failures: float

    @property
    def mean(self) -> float:
        return (self.successes + 1.0) / (self.successes + self.failures + 2.0)

    @property
    def variance(self) -> float:
        a, b = self.successes + 1.0, self.failures + 1.0
        return (a * b) / ((a + b) ** 2 * (a + b + 1.0))

    @property
    def count(self) -> float:
        return self.successes + self.failures


MAX_VARIANCE = 1.0 / 12.0  # variance of the uniform Beta(1, 1) prior


def information_gain_proxy(posterior: Beta) -> float:
    """Remaining uncertainty scaled to [0, 1]; the first observation of a context is the most informative."""
    return min(1.0, posterior.variance / MAX_VARIANCE)


def _digamma(x: float) -> float:
    """Digamma for x > 0: recurrence up to 6, then the asymptotic series (error below 1e-10 there)."""
    result = 0.0
    while x < 6.0:
        result -= 1.0 / x
        x += 1.0
    inv = 1.0 / x
    inv2 = inv * inv
    return result + math.log(x) - 0.5 * inv - inv2 * (1.0 / 12 - inv2 * (1.0 / 120 - inv2 / 252))


def _binary_entropy(p: float) -> float:
    return -sum(q * math.log(q) for q in (p, 1.0 - p) if q > 0.0)


MAX_INFORMATION_GAIN = math.log(2.0) - 0.5  # one outcome under the uniform Beta(1, 1) prior, in nats


def expected_information_gain(posterior: Beta) -> float:
    """Mutual information between the next outcome and P(success), scaled to [0, 1] by the uniform-prior value.

    The epistemic term of expected free energy (idea taken from the owner's ACAW prototype, ``core_drive.py``, 2026-12-13):
    H[E p] - E[H(p)] under Beta(a, b), with E[-p ln p] = a/(a+b) (psi(a+b+1) - psi(a+1)). Exact, unlike the variance proxy.
    """
    a, b = posterior.successes + 1.0, posterior.failures + 1.0
    n = a + b
    expected_entropy = (a / n) * (_digamma(n + 1.0) - _digamma(a + 1.0)) + (b / n) * (_digamma(n + 1.0) - _digamma(b + 1.0))
    return max(0.0, min(1.0, (_binary_entropy(a / n) - expected_entropy) / MAX_INFORMATION_GAIN))


def brier(pairs: Sequence[tuple[float, bool]]) -> float:
    return sum((p - (1.0 if outcome else 0.0)) ** 2 for p, outcome in pairs) / len(pairs) if pairs else 0.0


def calibration_table(pairs: Sequence[tuple[float, bool]], bins: int = 5) -> list[dict[str, float]]:
    table = []
    for index in range(bins):
        low, high = index / bins, (index + 1) / bins
        chosen = [(p, o) for p, o in pairs if low <= p < high or (index == bins - 1 and p == 1.0)]
        if chosen:
            table.append({"low": low, "high": high, "count": float(len(chosen)),
                          "mean_predicted": sum(p for p, _ in chosen) / len(chosen),
                          "observed_rate": sum(1 for _, o in chosen if o) / len(chosen)})
    return table
