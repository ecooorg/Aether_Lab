"""Generations: when a new agent takes the place of the base (Aether `docs/DEVELOPMENT_PLAN.md`, section 6).

    python -m island.generation propose --base ideas.a+b --tried ideas.a --count 2 --generation 1
    python -m island.generation compare --base ideas.a+b lives.json [...]

The rule and its numbers were written down before the first generation lived. The judge's marks are used unchanged,
one island at a time; this file only counts islands. Changed by the Owner's decision of 1.1.2027, before any life of
generation 10: memory is read from the far island, where one day does not teach the week, and beside the marks the
shares of solved tasks are compared, which show a gain that pass or fail hides. From generation 11 on initiative is
read from the far island too (Owner, 1.1.2027), and the forecast of itself from the last exam of the week in which
something failed (Owner, 2.1.2027, before the series were opened). The bars of the goals did not move.

From generation 12 on the rule also sees what only the far island offers, the bog and the kiln (Owner, 2.1.2027, before
any life of that generation): two marks with the bars of `far_judge.py` and the share of their tasks. They count for the
replacement; when a goal is held is told as before.
"""

import argparse
import json
import random
from math import comb

from . import far_judge, series
from .control import closed
from .ideas import PARTS
from .judge import marks

NEEDED = 0.9  # a mark is held on this share of the islands that measure it
COUNTED = 24  # fewer islands than this measure it: not measured
LOSS = 0.05  # a mark is worse when the islands lost against the base are this unlikely to be chance
GAIN = 0.01  # and better when the islands gained are this unlikely to be chance (eight marks are looked at)
HARMFUL = ("even", "chorus")  # did harm as written (docs/AGENT_LEADERS.md)
MEMORY, INITIATIVE = "2 memory", "4 initiative"
DRAWS = 20_000  # of the signs, when two shares are compared


def lived(lives: list[dict], learner: str, kind: str | None = None) -> list[dict]:
    """The lives of one learner on the first island, or on the island named by `kind`."""
    return [r for r in lives if r.get("learner") == learner and "failed" not in r and r.get("island") == kind]


def table(lives: list[dict], learner: str) -> dict:
    """mark -> {island: held} for one learner; an island that does not measure a mark is left out. Memory is read from
    the far islands alone, and so is initiative in series that lived it there (Owner, 1.1.2027: on the first island a
    strong agent leaves its copy with chance goals no errors to halve); the other marks from the first ones."""
    own = lived(lives, learner)
    held: dict = {MEMORY: {}}
    for seed in sorted({r["seed"] for r in own}):
        for mark, (passed, _) in marks([r for r in own if r["seed"] == seed]).items():
            held.setdefault(mark, {})
            if passed is not None and mark != MEMORY:
                held[mark][seed] = passed
    far = {(r["arm"], r["seed"]): r for r in lived(lives, learner, "far") if not r.get("change")}
    for arm, seed in sorted(far):
        if arm == "learner" and ("forgetful", seed) in far:
            passed = far_judge.remembers(far[arm, seed], far["forgetful", seed])
            if passed is not None:
                held[MEMORY][seed] = passed
    if any(arm == "aimless" for arm, _ in far):
        told = {seed: far_judge.starts_by_itself(far["learner", seed], far["aimless", seed])
                for arm, seed in far if arm == "aimless" and ("learner", seed) in far}
        held[INITIATIVE] = {seed: passed for seed, passed in sorted(told.items()) if passed is not None}
    return dict(sorted(held.items()))


def shares(lives: list[dict], learner: str) -> dict:
    """share -> {island: part of the exam tasks solved}: what the marks are made of, before pass and fail."""
    near = [r for r in lived(lives, learner) if r["arm"] == "learner"]
    far = [r for r in lived(lives, learner, "far") if r["arm"] == "learner" and not r.get("change")]

    def day(life, number):
        return next((e for d, e in life["exams"].items() if int(d) == number), None)

    return {
        "exam, day 7": {r["seed"]: day(r, 7)["all"] for r in near if not r.get("change") and day(r, 7)},
        "after a changed law, day 5": {r["seed"]: day(r, 5)["all"] for r in near if r.get("change") == "rule"
                                       and day(r, 5)},
        "three seasons, far island": {r["seed"]: far_judge.seasons([r]) for r in far},
    }


def abilities(lives: list[dict], learner: str) -> tuple[dict, dict]:
    """(marks, shares) of the bog and the kiln, island by island, as `table` and `shares` tell the others."""
    far = {r["seed"]: r for r in lived(lives, learner, "far") if r["arm"] == "learner" and not r.get("change")}
    far = {seed: r for seed, r in sorted(far.items()) if any(int(day) == 7 for day in r["exams"])}
    return ({"2 causes, bog": {seed: far_judge.waits(r) for seed, r in far.items()},
             "6 discovery, kiln": {seed: far_judge.discovers(r) for seed, r in far.items()}},
            {"bog and kiln, far island": {
                seed: (far_judge.mean([r], "steep") + far_judge.mean([r], "smelt")) / 2 for seed, r in far.items()}})


def holds(islands: dict) -> bool | None:
    """Whether a mark is held: `NEEDED` of the islands that measure it; None when too few do."""
    if len(islands) < COUNTED:
        return None
    return sum(islands.values()) >= NEEDED * len(islands)


def chance(more: int, less: int) -> float:
    """One-sided sign test: how likely at least `more` of `more + less` differing islands fall one way by chance."""
    total = more + less
    return sum(comb(total, k) for k in range(more, total + 1)) / 2**total if total else 1.0


def by_signs(differences: list[float]) -> float:
    """One-sided sign-flip test: how likely a sum at least this large is when every difference could as well be its
    opposite. Nothing is assumed about how the shares are spread."""
    total, dice = sum(differences), random.Random(0)
    moved = [d for d in differences if d]
    if not moved:
        return 1.0
    hits = sum(sum(d if dice.random() < 0.5 else -d for d in moved) >= total - 1e-9 for _ in range(DRAWS))
    return (hits + 1) / (DRAWS + 1)


def verdict(base: dict, new: dict, base_shares: dict | None = None, new_shares: dict | None = None) -> dict:
    """Island by island against the base. `replaces`: nothing worse and at least one mark or share better, beyond
    chance, and nothing that the base measures (nor memory in any case) left unmeasured."""
    rows, worse, better, missing = {}, [], [], []
    for mark, before in base.items():
        after = new.get(mark, {})
        shared = sorted(set(before) & set(after))
        if len(shared) < COUNTED:
            if len(before) >= COUNTED or mark == MEMORY:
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
    told = {}
    for name, before in (base_shares or {}).items():
        after = (new_shares or {}).get(name, {})
        shared = sorted(set(before) & set(after))
        if len(shared) < COUNTED:
            missing.append(name)
            continue
        gains = [after[s] - before[s] for s in shared]
        up, down = by_signs(gains), by_signs([-g for g in gains])
        told[name] = {"islands": len(shared), "base": round(sum(before[s] for s in shared) / len(shared), 3),
                      "new": round(sum(after[s] for s in shared) / len(shared), 3),
                      "better_by_chance": round(up, 4), "worse_by_chance": round(down, 4)}
        if down < LOSS:
            worse.append(name)
        if up < GAIN:
            better.append(name)
    return {"marks": rows, "shares": told, "worse": worse, "better": better, "missing": missing,
            "replaces": bool(better) and not worse and not missing}


def compared(lives: list[dict], base: str, new: str) -> dict:
    """The whole verdict on `new` from the lives of both."""
    told = []
    for learner in (base, new):
        marks_, shares_ = abilities(lives, learner)
        told.append((table(lives, learner) | marks_, shares(lives, learner) | shares_))
    return verdict(told[0][0], told[1][0], told[0][1], told[1][1])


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
        print(learner, json.dumps(compared(lives, args.base, learner)))
        print("  held on 90%:", [mark for mark, v in table(lives, learner).items() if holds(v)])


if __name__ == "__main__":
    main()
