"""Does the reader foretell better than the regression of the agent? Needs numpy; the lives are the base's.

    python -m island.reader_judge live --seeds 73101-73116 --out acts.json
    python -m island.reader_judge judge --acts acts.json --weights reader128.npz reader192.npz

For each island (first and far) the distinct acts of one life; from the first quarter, half and three quarters of them
the rest is foretold. Surprise is the mean of -log of the share given to what happened, never below a share of 0.01; an
effect not met so far counts 0.01 for both. The rule is in Aether, docs/IDEAS.md, section 16.
"""

import argparse
import json
import math
import multiprocessing

from . import intuition
from .physics import VERBS

MIZAR = "ideas.barren+hard+hindsight+hunger+kin+letter+out+rested+stirred"


def lived(job: tuple) -> dict:
    """The distinct acts of one life of the base, as (act, what was used, what came out)."""
    from . import far_run, run

    kind, seed = job
    runner, log = far_run if kind == "far" else run, []
    made = runner.make

    def make(*args, **more):
        agent = made(*args, **more)
        note = agent.note

        def keep(verb, old, new):
            log.append((verb, old, new))
            note(verb, old, new)

        agent.note = keep
        return agent

    runner.make = make
    try:
        runner.life("learner", seed, learner=MIZAR)
    finally:
        runner.make = made
    return {"kind": kind, "seed": seed, "log": log}


def regression(context: list, queries: list) -> list[float]:
    """The share given to what happened, and whether it was the largest, for each query."""
    from .ideas import HARD
    from .third import fit, keys_of, weighed

    out, fitted = [], {}
    for verb, flat, seen in queries:
        if verb not in fitted:
            samples = [item[1:] for item in context if item[0] == verb]
            fitted[verb] = fit(samples, HARD[verb]) if samples else ([], {})
        effects, weights = fitted[verb]
        share = weighed(weights, keys_of(flat, HARD[verb]), len(effects) + 1) if effects else [1.0]
        label = intuition.label_of(effects, seen)
        out.append((0.0 if label is None else share[label], label is not None and share[label] == max(share)))
    return out


def reading(weights: dict, context: list, queries: list) -> list[float]:
    from .reader import Held

    held, out = Held(weights, context), []
    for verb, flat, seen in queries:
        if verb not in held.acts:
            out.append((1.0, True) if intuition.quiet(seen) else (0.0, False))  # as the regression: nothing happens
            continue
        mine, share = held.shares(verb, [flat])
        label = intuition.label_of([held.effects[n][1] for n in mine[1:]], seen)
        told = 0.0 if label is None else float(share[0, label])
        out.append((told, label is not None and told >= float(share[0].max()) - 1e-6))
    return out


def judged(job: tuple) -> dict:
    from .reader import weights_of

    life, paths = job
    items = intuition.distinct([(verb, [tuple(t) for t in old], [t and tuple(t) for t in new])
                                for verb, old, new in life["log"] if verb in VERBS])
    out = {"kind": life["kind"], "seed": life["seed"]}
    for part in (0.25, 0.5, 0.75):
        cut = int(len(items) * part)
        if cut < 4 or len(items) - cut < 2:
            continue
        told = {"regression": regression(items[:cut], items[cut:])}
        told |= {path: reading(weights_of(path), items[:cut], items[cut:]) for path in paths}
        for name, lines in told.items():
            sums = out.setdefault(name, [0, 0.0, 0])
            sums[0] += len(lines)
            sums[1] -= sum(math.log(max(share, 0.01)) for share, _ in lines)
            sums[2] += sum(right for _, right in lines)
    return out


def main() -> None:
    from .trial import numbers

    parser = argparse.ArgumentParser()
    parser.add_argument("do", choices=("live", "judge"))
    parser.add_argument("--seeds", default="73101-73116")
    parser.add_argument("--kinds", default="near,far")
    parser.add_argument("--acts")
    parser.add_argument("--weights", nargs="+", default=[])
    parser.add_argument("--out")
    args = parser.parse_args()
    with multiprocessing.Pool() as pool:
        if args.do == "live":
            jobs = [(kind, seed) for seed in numbers(args.seeds) for kind in args.kinds.split(",")]
            lives = pool.map(lived, jobs, chunksize=1)
            with open(args.out, "w", encoding="utf-8") as file:
                json.dump(lives, file)
            return
        with open(args.acts, encoding="utf-8") as file:
            lives = json.load(file)
        told = pool.map(judged, [(life, args.weights) for life in lives], chunksize=1)
    for kind in ("near", "far"):
        mine = [one for one in told if one["kind"] == kind]
        base = None
        for name in ("regression", *args.weights):
            count, surprise, right = (sum(one[name][n] for one in mine if name in one) for n in range(3))
            if not count:
                continue
            base = base or surprise / count
            print(f"{kind} ({len(mine)} islands, {count} forecasts) {name}: surprise {surprise / count:.3f} "
                  f"({surprise / count / base:.2f} of the regression's), right {right / count:.3f}")


if __name__ == "__main__":
    main()
