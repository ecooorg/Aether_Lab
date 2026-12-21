"""Ported from Evolution_Lab 4.99 unchanged in its rule.

Paired, interleaved benchmark with warm-up, several input sets, a noise control and a stability gate.

Every round times the baseline, the candidate and a second copy of the baseline (the control) on the same input,
in a rotating order, so drift and cache effects hit all three alike. The control gives the measured noise floor:
an improvement is accepted only when it is above both a fixed minimum and the noise, on every input set, and the
candidate wins in nearly all paired rounds. All raw measurements are returned so they can be stored.
"""

from __future__ import annotations

import statistics
import time
from collections.abc import Callable

Function = Callable[[list[int]], object]
Timer = Callable[[], float]

WARMUP_ROUNDS = 2
ROUNDS = 9
MIN_IMPROVEMENT = 0.10  # candidate must be at least 10% faster (ratio >= 1.10) on every input set
NOISE_MULTIPLIER = 3.0
NO_REGRESSION_RATIO = 0.97  # an input set a target declares as "no headroom": the candidate may not be slower than this
MIN_WIN_RATE = 0.9
MAX_RELATIVE_SPREAD = 0.5  # relative spread of the paired ratios above which the result counts as unstable


def input_sets() -> dict[str, list[int]]:
    """Several deterministic inputs with different duplicate density and order."""
    return {
        "dense_duplicates": [((index * 7919) % 97) for index in range(3000)],
        "mixed": [((index * 7919) % 997) for index in range(3500)],
        "mostly_unique": [((index * 7919) % 4001) for index in range(2500)],
        "descending": list(range(1500, -1, -1)) + list(range(700, -1, -1)),
    }


def _time(function: Function, values: list[int], timer: Timer) -> float:
    started = timer()
    function(values)
    return timer() - started


def _spread(values: list[float]) -> float:
    """Median absolute deviation divided by the median (relative, robust)."""
    median = statistics.median(values)
    if median == 0:
        return 0.0
    return statistics.median(abs(value - median) for value in values) / abs(median)


def measure(
    baseline: Function,
    candidate: Function,
    *,
    rounds: int = ROUNDS,
    warmup: int = WARMUP_ROUNDS,
    timer: Timer = time.perf_counter,
    sets: dict[str, list[int]] | None = None,
) -> dict:
    sets = sets or input_sets()
    order = [("baseline", baseline), ("candidate", candidate), ("control", baseline)]
    result_sets = {}
    for name, values in sets.items():
        for _ in range(warmup):
            for _label, function in order:
                function(values)
        rows = []
        for round_index in range(rounds):
            shift = round_index % len(order)
            rotated = order[shift:] + order[:shift]
            times = {label: _time(function, values, timer) for label, function in rotated}
            rows.append({"round": round_index + 1, **times})
        ratios = [row["baseline"] / row["candidate"] if row["candidate"] else float("inf") for row in rows]
        control = [row["baseline"] / row["control"] if row["control"] else float("inf") for row in rows]
        result_sets[name] = {
            "input_size": len(values),
            "rounds": rows,
            "median_ratio": statistics.median(ratios),
            "ratio_spread": _spread(ratios),
            "win_rate": sum(1 for ratio in ratios if ratio > 1.0) / len(ratios),
            "control_median_ratio": statistics.median(control),
            "noise": max(abs(statistics.median(control) - 1.0), _spread(control)),
            "baseline_median_seconds": statistics.median(row["baseline"] for row in rows),
            "candidate_median_seconds": statistics.median(row["candidate"] for row in rows),
        }
    return {"method": "interleaved_paired@1", "warmup_rounds": warmup, "rounds": rounds, "sets": result_sets}


def evaluate(measurement: dict, no_regression_sets: tuple[str, ...] = ()) -> dict:
    """Apply the acceptance rule to a measurement. Returns verdict, reasons and summary numbers.

    Sets named in ``no_regression_sets`` (owner decision 2026-12-14) have no headroom for the target: the baseline is
    already optimal there, so the candidate only has to stay at or above ``NO_REGRESSION_RATIO``.
    Every other set keeps the full rule.
    """
    reasons = []
    ratios, noises = [], []
    for name, entry in measurement["sets"].items():
        ratios.append(entry["median_ratio"])
        noises.append(entry["noise"])
        if name in no_regression_sets:
            if entry["median_ratio"] < NO_REGRESSION_RATIO:
                ratio = entry["median_ratio"]
                reasons.append(f"{name}: regression, median ratio {ratio:.3f} below {NO_REGRESSION_RATIO:.3f}")
            if entry["ratio_spread"] > MAX_RELATIVE_SPREAD:
                reasons.append(f"{name}: unstable, relative spread {entry['ratio_spread']:.2f}")
            continue
        required = 1.0 + max(MIN_IMPROVEMENT, NOISE_MULTIPLIER * entry["noise"])
        if entry["median_ratio"] < required:
            reasons.append(f"{name}: median ratio {entry['median_ratio']:.3f} below required {required:.3f}")
        if entry["win_rate"] < MIN_WIN_RATE:
            reasons.append(f"{name}: candidate won only {entry['win_rate']:.2f} of paired rounds")
        if entry["ratio_spread"] > MAX_RELATIVE_SPREAD:
            reasons.append(f"{name}: unstable, relative spread {entry['ratio_spread']:.2f}")
    verdict = "accepted" if not reasons else "rejected"
    return {
        "verdict": verdict,
        "reasons": reasons,
        "min_median_ratio": min(ratios),
        "median_of_median_ratios": statistics.median(ratios),
        "max_noise": max(noises),
        "worst_spread": max(e["ratio_spread"] for e in measurement["sets"].values()),
    }
