"""The agent's own proposer: it writes new sets of rules (`rules.py`) and learns which ones are worth trying.

    python -m island.rulesmith first --out island/rulesets/r1.json
    python -m island.rulesmith plan r1 --seeds 58001-58008 --base ideas.a+b
    python -m island.rulesmith next --kept r1 r2 --lives r1.json r2.json --out island/rulesets/r3.json

No model from outside takes part: the proposals come from changes drawn by chance and from a small network of its own,
taught only on what earlier proposals did in the agent's own lives. The practice islands of a round are never used to
judge; a winner is confirmed on unseen islands as any candidate is.
"""

import argparse
import json
import random
from pathlib import Path

import numpy as np

from . import rules, series
from .control import closed

ARMS = "learner.none,learner.rule"


def score(lives: list[dict]) -> dict:
    """learner -> {island: points}: the day-7 exam, one point for relearning a changed law, one for never falling."""
    by = {(r["learner"], r["change"] or "none", r["seed"]): r for r in lives if "failed" not in r}
    out: dict = {}
    for (learner, change, seed), usual in by.items():
        changed = by.get((learner, "rule", seed))
        if change != "none" or changed is None:
            continue
        shares = [usual["exams"][day]["all"] for day in sorted(usual["exams"], key=int)]
        fall = max((a - b for i, a in enumerate(shares) for b in shares[i + 1:]), default=0.0)
        back = changed["exams"]["5"]["all"] / usual["exams"]["5"]["all"] if usual["exams"]["5"]["all"] else 0.0
        out.setdefault(learner, {})[seed] = shares[-1] + (back >= 0.8) + (fall <= 0.05)
    return out


def gains(name: str, base: str, points: dict) -> dict:
    """number of a rule set -> points gained over the hand-written rules (number 0) on the same islands."""
    usual = points.get(f"ruled.{name}-0.{base}", {})
    out = {}
    for learner, islands in points.items():
        if not learner.startswith(f"ruled.{name}-"):
            continue
        shared = sorted(set(islands) & set(usual))
        if shared:
            number = int(learner.split(".")[1].rpartition("-")[2])
            out[number] = sum(islands[s] - usual[s] for s in shared) / len(shared)
    return out


def tokens(expr: list, slot: str, above: str = "top") -> list[str]:
    name = f"f:{expr[1]}" if expr[0] == "f" else "c" if expr[0] == "c" else expr[0]
    out = [f"{slot}:{name}", f"{slot}:{above}>{name}"]
    if expr[0] not in "cf":
        out += tokens(expr[1], slot, expr[0]) + tokens(expr[2], slot, f"{expr[0]}2")
    elif expr[0] == "c":
        out += [f"{slot}:{above}>c={expr[1]}"]
    return out


def told(rule_set: dict) -> list[str]:
    return [t for slot in rules.SLOTS for t in tokens((rules.DEFAULT | rule_set)[slot], slot)]


class Net:
    """Five small networks on different halves of chance: their mean is the forecast, their spread the doubt."""

    def __init__(self, sets: list[dict], gained: list[float], seed: int = 0):
        self.names = sorted({t for s in sets for t in told(s)})
        x, y = np.array([self.seen(s) for s in sets]), np.array(gained)
        self.parts = []
        for k in range(5):
            dice = np.random.default_rng(seed + k)
            rows = dice.integers(0, len(y), len(y))
            a, b = dice.normal(0, 0.1, (x.shape[1], 12)), dice.normal(0, 0.1, 12)
            for _ in range(600):
                hidden = np.tanh(x[rows] @ a)
                off = (hidden @ b - y[rows]) / len(y)
                grad_b = hidden.T @ off + 0.01 * b
                grad_a = x[rows].T @ (np.outer(off, b) * (1 - hidden**2)) + 0.01 * a
                a, b = a - 0.05 * grad_a, b - 0.05 * grad_b
            self.parts.append((a, b))

    def seen(self, rule_set: dict) -> list[float]:
        counts = {}
        for t in told(rule_set):
            counts[t] = counts.get(t, 0) + 1
        return [1.0] + [counts.get(t, 0) / 2 for t in self.names]

    def forecast(self, rule_set: dict) -> tuple[float, float]:
        x = np.array(self.seen(rule_set))
        all_ = [float(np.tanh(x @ a) @ b) for a, b in self.parts]
        return float(np.mean(all_)), float(np.std(all_))


def first(count: int, seed: int) -> list[dict]:
    """The hand-written rules and `count` changes of them."""
    dice, out = random.Random(seed), [dict(rules.DEFAULT)]
    while len(out) <= count:
        made = rules.mutate(out[0], dice)
        if made not in out:
            out.append(made)
    return out


def following(history: list[tuple[dict, float]], count: int, seed: int) -> list[dict]:
    """The hand-written rules, then children of the best so far: most picked by the network, some left to chance."""
    dice = random.Random(seed)
    history = [(rules.DEFAULT | s, gain) for s, gain in history]  # a set of an older language lacks the newer places
    net = Net([s for s, _ in history], [g for _, g in history], seed)
    parents = [s for s, _ in sorted(history, key=lambda h: -h[1])[:8]]
    tried = [s for s, _ in history]
    pool = []
    while len(pool) < 20 * count:
        mother = dice.choice(parents)
        if dice.random() < 0.3:  # a place of another good parent
            slot = dice.choice(tuple(rules.SLOTS))
            mother = mother | {slot: dice.choice(parents)[slot]}
        made = rules.mutate(mother, dice)
        if made not in tried and made not in pool:
            pool.append(made)
    hopes = sorted(pool, key=lambda s: -sum(net.forecast(s)))
    picked = hopes[: count * 3 // 4]
    picked += dice.sample([s for s in pool if s not in picked], count - len(picked))
    return [dict(rules.DEFAULT), *picked]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="what", required=True)
    for what in ("first", "next"):
        one = sub.add_parser(what)
        one.add_argument("--out", required=True)
        one.add_argument("--count", type=int, default=39)
        one.add_argument("--seed", type=int, default=1)
    sub.choices["next"].add_argument("--kept", nargs="+", required=True)
    sub.choices["next"].add_argument("--lives", nargs="+", required=True)
    sub.choices["next"].add_argument("--base", required=True)
    plan = sub.add_parser("plan")
    plan.add_argument("name")
    plan.add_argument("--seeds", required=True)
    plan.add_argument("--base", required=True)
    args = parser.parse_args()
    if args.what == "plan":
        kept = json.loads((rules.SETS / f"{args.name}.json").read_text(encoding="utf-8"))["rules"]
        learners = ",".join(f"ruled.{args.name}-{n}.{args.base}" for n in range(len(kept)))
        print(f"--learners {learners} --lives {ARMS} --seeds {args.seeds}")
        return
    if args.what == "first":
        made = first(args.count, args.seed)
    else:
        lives = []
        for path in args.lives:
            lives += series.read(path)
        points, history = score(closed(lives)), []
        for name in args.kept:
            kept = json.loads((rules.SETS / f"{name}.json").read_text(encoding="utf-8"))["rules"]
            history += [(kept[n], gain) for n, gain in gains(name, args.base, points).items()]
        made = following(history, args.count, args.seed)
        best = max(history, key=lambda h: h[1])
        print(f"tried {len(history)}; best gain {best[1]:+.3f}: {json.dumps(best[0])}")
    Path(args.out).write_text('{"rules": [\n' + ",\n".join(json.dumps(s) for s in made) + "\n]}\n", encoding="utf-8")


if __name__ == "__main__":
    main()
