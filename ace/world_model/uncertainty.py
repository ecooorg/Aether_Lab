"""Beta-Bernoulli uncertainty and calibration measures."""

from __future__ import annotations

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
