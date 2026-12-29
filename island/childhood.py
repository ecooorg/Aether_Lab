"""The childhood of the third learner: `python -m island.childhood` writes `childhood.json`.

The second learner lives on islands 101 to 124, each with laws of its own, and keeps only what its own acts changed.
From the first quarter, half and three quarters of each life it forecasts the rest; the size of every feature is changed
as long as that lowers the mean surprise on islands 101 to 118. Islands 119 to 124 only show whether it holds elsewhere.
"""

import argparse
import json
import math
import multiprocessing

from . import world as w
from .model import describe, merge
from .second import Second, quiet
from .third import CHILDHOOD, fit, keys_of, weighed

GROWN_ON, CHECKED_ON = range(101, 119), range(119, 125)
SIZES = (0.0, 0.4, 1.0, 1.8, 3.0)
GAIN = 0.002  # a size is changed only when the mean surprise falls by more


def lived(seed: int, learner=Second) -> list[tuple]:
    """What the agent noted in one life: (verb, inputs, outcome), in order."""
    island, agent, log = w.Island(seed), learner(seed), []
    note = agent.note

    def keep(verb, old, new):
        log.append((verb, old, new))
        note(verb, old, new)

    agent.note = keep
    senses = island.senses()
    for _ in range(w.WEEK * w.DAY):
        senses = island.step(agent.act(senses))
    return log


def surprise(job) -> tuple[float, int, int]:
    """(sum of surprise, forecasts, right ones) for one verb of one life."""
    log, verb, scale = job
    last = {}
    for told, old, new in log:
        if told == verb:
            flat = tuple(value for thing in old for value in thing)
            last.pop(flat, None)
            last[flat] = describe(old, new)
    items, total, count, right = list(last.items()), 0.0, 0, 0
    for part in (0.25, 0.5, 0.75):
        cut = int(len(items) * part)
        if cut < 4 or len(items) - cut < 2:
            continue
        effects, weights = fit(items[:cut], scale)
        for flat, outcome in items[cut:]:
            share = weighed(weights, keys_of(flat, scale), len(effects) + 1)
            label = 0 if quiet(outcome) else next(
                (1 + n for n, effect in enumerate(effects) if merge(effect, outcome) is not None), None)
            total -= math.log(0.01 if label is None else max(share[label], 0.01))
            count += 1
            right += label is not None and share[label] == max(share)
    return total, count, right


def mean_surprise(pool, logs, verb, scale) -> tuple[float, float]:
    results = pool.map(surprise, [(log, verb, scale) for log in logs], chunksize=2)
    count = sum(r[1] for r in results)
    return sum(r[0] for r in results) / count, sum(r[2] for r in results) / count


def grow(pool, logs, verb, sweeps: int = 2) -> dict[tuple, float]:
    two = verb in w.TWO_HANDED
    scale = {(i,): 1.0 for i in range(6 if two else 3)}
    if two:
        scale |= {(i, j): 0.0 for i in range(3) for j in range(3, 6)}
    now = mean_surprise(pool, logs, verb, scale)[0]
    for _ in range(sweeps):
        moved = False
        for key in list(scale):
            for size in SIZES:
                if size == scale[key]:
                    continue
                tried = scale | {key: size}
                then = mean_surprise(pool, logs, verb, tried)[0]
                if then < now - GAIN:
                    scale, now, moved = tried, then, True
        if not moved:
            break
    return scale


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(CHILDHOOD))
    args = parser.parse_args()
    even = {verb: {} for verb in w.VERBS}
    with multiprocessing.Pool() as pool:
        logs = pool.map(lived, [*GROWN_ON, *CHECKED_ON], chunksize=1)
        grown, checked = logs[:len(GROWN_ON)], logs[len(GROWN_ON):]
        told = {"grown_on": list(GROWN_ON), "checked_on": list(CHECKED_ON), "scale": {}, "right_elsewhere": {}}
        for verb in w.VERBS:
            scale = grow(pool, grown, verb)
            told["scale"][verb] = [[list(key), size] for key, size in scale.items()]
            told["right_elsewhere"][verb] = [round(mean_surprise(pool, checked, verb, s)[1], 3)
                                             for s in (even[verb], scale)]
            print(verb, {k: s for k, s in scale.items() if s}, "right elsewhere, before and after",
                  told["right_elsewhere"][verb], flush=True)
    with open(args.out, "w", encoding="utf-8") as out:
        json.dump(told, out, indent=1)
        out.write("\n")


if __name__ == "__main__":
    main()
