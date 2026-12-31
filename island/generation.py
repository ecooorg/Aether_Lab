"""Generations: when a new agent takes the place of the base (Aether `docs/DEVELOPMENT_PLAN.md`, section 4).

    python -m island.generation propose --base ideas.a+b --tried ideas.a --count 2 --generation 1
    python -m island.generation compare --base ideas.a+b lives.json [...]

The rule and its numbers were written down before the first generation lived. The judge's marks are used unchanged,
one island at a time; this file only counts islands.
"""

import argparse
import json
import random
from math import comb

from . import series
from .control import closed
from .ideas import PARTS
from .judge import marks

NEEDED = 0.9  # a mark is held on this share of the islands that measure it
COUNTED = 24  # fewer islands than this measure it: not measured
LOSS = 0.05  # a mark is worse when the islands lost against the base are this unlikely to be chance
GAIN = 0.01  # and better when the islands gained are this unlikely to be chance (eight marks are looked at)
HARMFUL = ("even", "chorus")  # did harm as written (docs/AGENT_LEADERS.md)


def table(lives: list[dict], learner: str) -> dict:
    """mark -> {island: held} for one learner; an island that does not measure a mark is left out."""
    own = [r for r in lives if r.get("learner") == learner and "failed" not in r]
    held: dict = {}
    for seed in sorted({r["seed"] for r in own}):
        for mark, (passed, _) in marks([r for r in own if r["seed"] == seed]).items():
            held.setdefault(mark, {})
            if passed is not None:
                held[mark][seed] = passed
    return held


def holds(islands: dict) -> bool | None:
    """Whether a mark is held: `NEEDED` of the islands that measure it; None when too few do."""
    if len(islands) < COUNTED:
        return None
    return sum(islands.values()) >= NEEDED * len(islands)


def chance(more: int, less: int) -> float:
    """One-sided sign test: how likely at least `more` of `more + less` differing islands fall one way by chance."""
    total = more + less
    return sum(comb(total, k) for k in range(more, total + 1)) / 2**total if total else 1.0


def verdict(base: dict, new: dict) -> dict:
    """Island by island against the base. `replaces`: no mark worse and at least one better, both beyond chance."""
    rows, worse, better, missing = {}, [], [], []
    for mark, before in base.items():
        after = new.get(mark, {})
        shared = sorted(set(before) & set(after))
        if len(shared) < COUNTED:
            if len(before) >= COUNTED:
                missing.append(mark)  # the base is measured and the new one is not: nothing is taken on trust
            continue
        lost = sum(before[s] and not after[s] for s in shared)
        gained = sum(after[s] and not before[s] for s in shared)
        rows[mark] = {"islands": len(shared), "base": sum(before[s] for s in shared),
                      "new": sum(after[s] for s in shared), "lost": lost, "gained": gained}
        if chance(lost, gained) < LOSS:
            worse.append(mark)
        if chance(gained, lost) < GAIN:
            better.append(mark)
    return {"marks": rows, "worse": worse, "better": better, "missing": missing,
            "replaces": bool(better) and not worse and not missing}


def parts_of(learner: str) -> frozenset:
    return frozenset(learner.split(".", 1)[1].split("+"))


def proposals(base: str, tried: list[str], count: int, generation: int) -> list[str]:
    """What the program itself proposes: the base with one part added or taken away, never one tried before."""
    family, own = base.split(".", 1)[0], parts_of(base)
    seen = {parts_of(name) for name in tried} | {own}
    pool = [own ^ {part} for part in PARTS if part not in HARMFUL]
    pool = [parts for parts in pool if parts and parts not in seen]
    random.Random(f"generation {generation}").shuffle(pool)
    return [f"{family}.{'+'.join(sorted(parts))}" for parts in pool[:count]]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="what", required=True)
    propose = sub.add_parser("propose")
    propose.add_argument("--base", required=True)
    propose.add_argument("--tried", nargs="*", default=[])
    propose.add_argument("--count", type=int, default=2)
    propose.add_argument("--generation", type=int, required=True)
    compare = sub.add_parser("compare")
    compare.add_argument("--base", required=True)
    compare.add_argument("files", nargs="+")
    args = parser.parse_args()
    if args.what == "propose":
        print(",".join(proposals(args.base, args.tried, args.count, args.generation)))
        return
    lives = []
    for path in args.files:
        lives += series.read(path)
    base = table(closed(lives), args.base)
    print("base", {mark: f"{sum(v.values())}/{len(v)}" for mark, v in base.items()})
    for learner in sorted({r["learner"] for r in lives if "learner" in r} - {args.base}):
        new = table(lives, learner)
        print(learner, json.dumps(verdict(base, new)))
        print("  held on 90%:", [mark for mark, v in new.items() if holds(v)])


if __name__ == "__main__":
    main()
