"""The workshop of its own code: the program rewrites one piece of the agent and tries it on recorded lives, in seconds.

    python -m island.workshop believe --records believe.json.gz --out kept.json

A piece of code is a formula over what the agent can see at that place; nothing of it is run as Python. The program
starts from the piece as it stands and from formulas drawn by chance, crosses and changes those that do well on a first
part of the islands, chooses among its best on a second, and is told once, on a third, whether the piece it kept beats
the present one. No model from outside and no formula of the assistant takes part. What the signs are, the assistant
wrote; what to make of them, the program finds.

It proposes and decides nothing: a kept piece enters the agent only as a candidate of a generation (`generation.py`),
and neither the judge nor the worlds can be reached from here. Why: lives are dear (`rulesmith.py` needed hundreds for
one round), and this place of the agent changes no act, so the same records answer for any number of formulas.

The first place, `believe`: how far to believe one step of a plan that was never tried. The records (`lab/workshop` of
the private store) hold, for each exam, the plan of every task with the signs of its guessed steps and whether the task
was then solved.
"""

import argparse
import gzip
import json
import random
from pathlib import Path

import numpy as np

from .bench import ranking_score

SIGNS = ("hindsight", "told", "unlike", "agree", "second", "cases", "conditions", "acts", "rules", "value", "missed",
         "taken", "same", "count")
PRESENT = {"believe": ["f", "hindsight"]}  # the piece as the base has it
OPS = {"add": np.add, "sub": np.subtract, "mul": np.multiply, "min": np.minimum, "max": np.maximum,
       "gt": lambda a, b: (a > b) * 1.0}
NUMBERS = (0.0, 0.1, 0.25, 0.5, 0.75, 0.9, 1.0, 2.0)
SIZE, PRICE = 25, 0.0008  # nodes of a formula at most, and what each costs it
POOL, ROUNDS, BEST = 150, 50, 40
LEAST, NO_PLAN = 1e-4, -99.0


def value(piece: list, signs: dict):
    if piece[0] == "c":
        return piece[1]
    if piece[0] == "f":
        return signs[piece[1]]
    if piece[0] == "if":
        return np.where(np.asarray(value(piece[1], signs)) > 0.5, value(piece[2], signs), value(piece[3], signs))
    return OPS[piece[0]](value(piece[1], signs), value(piece[2], signs))


def size(piece: list) -> int:
    return 1 if piece[0] in "cf" else 1 + sum(size(part) for part in piece[1:])


class Exams:
    """Recorded exams: for every task whether it was solved, whether there was a plan, and the signs of its steps."""

    def __init__(self, records: list):
        steps, self.exams = [], []
        for record in records:
            solved = [task["solved"] for task in record["tasks"]]
            if all(solved) or not any(solved):
                continue  # no order to foretell
            places = []
            for task in record["tasks"]:
                places.append((len(steps), len(steps) + len(task["steps"]), task["plan"]))
                steps += task["steps"]
            self.exams.append((solved, places))
        self.signs = dict(zip(SIGNS, np.array(steps, float).reshape(-1, len(SIGNS)).T, strict=True))
        self.count = len(steps)

    def orders(self, piece: list) -> list[float]:
        """For each exam the chance that a solved task was foretold above a failed one (`bench.ranking_score`)."""
        told = np.clip(np.nan_to_num(np.broadcast_to(value(piece, self.signs), (self.count,))), LEAST, 1.0)
        sums = np.concatenate([[0.0], np.cumsum(np.log(told))])
        return [ranking_score([round(float(sums[end] - sums[first]), 9) if plan else NO_PLAN
                               for first, end, plan in places], solved) for solved, places in self.exams]

    def worth(self, piece: list) -> float:
        return float(np.mean(self.orders(piece)))


def parts(records: list, seed: int = 7) -> tuple[Exams, Exams, Exams]:
    """Islands, not exams, are dealt out: half to grow on, a quarter to choose on, a quarter for one look."""
    islands = sorted({record["island"] for record in records})
    random.Random(seed).shuffle(islands)
    of = {island: (0, 0, 1, 2)[n % 4] for n, island in enumerate(islands)}
    return tuple(Exams([r for r in records if of[r["island"]] == n]) for n in range(3))


def drawn(dice: random.Random, deep: int = 3) -> list:
    if deep == 0 or dice.random() < 0.25:
        return ["f", dice.choice(SIGNS)] if dice.random() < 0.7 else ["c", dice.choice(NUMBERS)]
    act = dice.choice((*OPS, "if"))
    return [act, *(drawn(dice, deep - 1) for _ in range(3 if act == "if" else 2))]


def paths(piece: list, before: tuple = ()):
    yield before
    if piece[0] not in "cf":
        for n, part in enumerate(piece[1:], 1):
            yield from paths(part, (*before, n))


def at(piece: list, path: tuple) -> list:
    for n in path:
        piece = piece[n]
    return piece


def put(piece: list, path: tuple, part: list) -> list:
    if not path:
        return part
    out = list(piece)
    out[path[0]] = put(out[path[0]], path[1:], part)
    return out


def grown(seed: int, present: list, grow: Exams, rounds: int = ROUNDS) -> list[list]:
    """The best formulas of one line of development, best first."""
    dice, known = random.Random(seed), {}

    def worth(piece):
        key = json.dumps(piece)
        if key not in known:
            known[key] = grow.worth(piece) - PRICE * size(piece)
        return known[key]

    pool = [present, *(drawn(dice) for _ in range(POOL - 1))]
    for _ in range(rounds):
        pool.sort(key=worth, reverse=True)
        new = pool[:15]
        while len(new) < POOL:
            piece, other = (pool[min(dice.sample(range(len(pool)), 4))] for _ in "ab")
            part = at(other, dice.choice(list(paths(other)))) if dice.random() < 0.5 else drawn(dice, 2)
            piece = put(piece, dice.choice(list(paths(piece))), part)
            if size(piece) <= SIZE:
                new.append(piece)
        pool = new
    return [json.loads(key) for key in sorted(known, key=known.get, reverse=True)[:BEST]]


def rewritten(present: list, records: list, lines: int = 6, rounds: int = ROUNDS) -> dict:
    """The piece the program would keep, and how it did beside the present one on islands neither grew on."""
    grow, pick, look = parts(records)
    best = [piece for seed in range(lines) for piece in grown(seed, present, grow, rounds)]
    kept = max([present, *best], key=pick.worth)
    gains = np.subtract(look.orders(kept), look.orders(present))
    return {"present": present, "kept": kept, "exams": len(gains), "before": look.worth(present),
            "after": look.worth(kept), "gain": float(gains.mean()),
            "error": float(gains.std(ddof=1) / len(gains) ** 0.5)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("place", choices=tuple(PRESENT))
    parser.add_argument("--records", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    records = json.loads(gzip.decompress(args.records.read_bytes()))
    told = rewritten(PRESENT[args.place], records)
    args.out.write_text(json.dumps({"place": args.place, **told}, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(told))


if __name__ == "__main__":
    main()
