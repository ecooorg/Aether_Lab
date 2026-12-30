"""The breeder: a program, not the assistant, proposes which switches to try next (track E, step 1.7).

`python -m island.breeder --generation 1 --seeds 501-504 --start ideas-names... [lives.json ...]`

It reads every earlier life it is given, ranks the mixtures that lived, and prints the plan of the next generation
for `island.yml`: the best mixtures again, on new islands, and children of the better half, each a crossing of two with
a few switches changed. Nothing is kept beside the lives themselves, so the record of a run is the record of its lives.

A mixture is ranked first by the bar it holds least often, then by the exam of day 7. Read from its own life: ranking of
its chances, steps beside the noise, no fall of a day's exam. Read where two more lives were lived beside it: learning
anew after a changed law (`learner.rule`) and initiative (`aimless.none`). Generations measured in different ways are
not to be ranked together. The bars on islands the breeder has not seen are asked of its best mixtures afterwards.
"""

import argparse
import json
import random
from pathlib import Path

from .ideas import PARTS
from .judge import EXACT

PREFIX = "finder."
LIVES = "learner.none,learner.rule,aimless.none"  # what each mixture lives on each island
SIZE, ELITE, PARENTS = 16, 4, 8
SLOW = {"market"}  # a life takes two to three times as long, and one such part held a whole generation back


def genes(learner: str) -> frozenset:
    return frozenset(p for p in learner.removeprefix(PREFIX).split("+") if p)


def name(parts) -> str:
    return PREFIX + "+".join(p for p in PARTS if p in parts)


def held(life: dict, rule: dict | None = None, aimless: dict | None = None) -> tuple:
    """Ranking (None: nothing to rank), noise, no fall, learning anew, initiative (None: that life was not lived)."""
    days = [life["exams"][d] for d in sorted(life["exams"], key=int)]
    last, shares = days[-1], [d["all"] for d in days]
    a, b = last["ranking"], last["ranking_by_simplicity"]
    ranking = None if a is None and last["all"] == 1 else a is not None and a >= 0.70 and a >= b + 0.05
    fall = max((x - y for i, x in enumerate(shares) for y in shares[i + 1:]), default=0.0)
    anew = None
    if rule is not None:  # as the judge: day 5 after the change at least 0.8 of the unchanged life
        usual = life["exams"]["5"]["all"]
        anew = bool(usual) and rule["exams"]["5"]["all"] / usual >= 0.8
    own = None
    if aimless is not None:  # half the errors of chance goals, where chance makes any
        other = aimless["exams"][max(aimless["exams"], key=int)]["all"]
        own = other < 1 and 1 - last["all"] <= (1 - other) / 2 + EXACT and life["owner_touches"] == 0
    return ranking, life["noise_share"] <= 0.02, fall <= 0.05 + EXACT, anew, own


def fitness(lives: list) -> tuple:
    """(the weakest share of islands among the bars, the mean exam of the last day); a broken life holds nothing."""
    good = [r for r in lives if "failed" not in r]
    if len(good) < len(lives) or not good:
        return 0.0, 0.0
    beside = {(r.get("arm"), r.get("change"), r["seed"]): r for r in good}
    own = [r for r in good if r.get("arm") == "learner" and not r.get("change")]
    if not own:
        return 0.0, 0.0
    shares = []
    for column in zip(*(held(r, beside.get(("learner", "rule", r["seed"])), beside.get(("aimless", None, r["seed"])))
                        for r in own), strict=True):
        counted = [v for v in column if v is not None]
        shares.append(sum(counted) / len(counted) if counted else 1.0)
    exam = sum(r["exams"][max(r["exams"], key=int)]["all"] for r in own) / len(own)
    return min(shares), round(exam, 4)


def ranked(lives: list) -> list:
    """Every mixture that lived, best first, with the number of islands it lived on."""
    by: dict = {}
    for r in lives:
        if (r.get("arm"), r.get("change")) in (("learner", None), ("learner", "rule"), ("aimless", None)) \
                and r.get("learner", "").startswith(PREFIX):
            by.setdefault(name(genes(r["learner"])), []).append(r)
    table = [(m, fitness(rs), len({r["seed"] for r in rs})) for m, rs in by.items()]
    # one more island held and one more missed are imagined, so that four lucky islands do not outrank twelve good ones
    return sorted(table, key=lambda x: ((x[1][0] * x[2] + 1) / (x[2] + 2), x[1][1], x[2], x[0]), reverse=True)


def mutate(parts: set, rng: random.Random) -> set:
    for part in PARTS:
        if rng.random() < 1.5 / len(PARTS):
            parts ^= {part}
    return parts - SLOW


def offspring(best: list, tried: set, rng: random.Random, count: int) -> list:
    """`count` mixtures never tried: crossings of two of `best` (mixture names), then changed."""
    out: list = []
    while len(out) < count:
        one, two = (genes(rng.choice(best)), genes(rng.choice(best))) if len(best) > 1 else (genes(best[0]),) * 2
        child = {p for p in PARTS if p in (one if rng.random() < 0.5 else two)}
        child = name(mutate(child, rng))
        if child not in tried and genes(child):
            tried.add(child)
            out.append(child)
    return out


def proposal(lives: list, generation: int, start: list) -> list:
    """The mixtures of the next generation."""
    rng = random.Random(f"breeder {generation}")
    table = ranked(lives)
    if not table:
        first = [name(genes(m)) for m in start]
        return first + offspring(first, set(first), rng, SIZE - len(first))
    elite = [m for m, _, _ in table[:ELITE]]
    return elite + offspring([m for m, _, _ in table[:PARENTS]], {m for m, _, _ in table}, rng, SIZE - len(elite))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("lives", nargs="*")
    parser.add_argument("--generation", type=int, required=True)
    parser.add_argument("--seeds", required=True, help="islands no earlier generation lived on")
    parser.add_argument("--start", nargs="*", default=[], help="mixtures of the first generation, chosen by hand")
    args = parser.parse_args()
    unknown = [m for m in args.start if not m.startswith(PREFIX) or not genes(m) <= set(PARTS)]
    if unknown:  # `--start` takes every word after it, so a file of lives put there would pass for a mixture
        parser.error(f"not mixtures: {unknown}")
    lives = [r for path in args.lives for r in json.loads(Path(path).read_text(encoding="utf-8"))]
    for mixture, (weakest, exam), count in ranked(lives)[:PARENTS]:
        print(f"# {weakest:.2f} {exam:.3f} {count:3d}  {mixture}")
    chosen = proposal(lives, args.generation, args.start)
    print(f"--learners {','.join(chosen)} --lives {LIVES} --seeds {args.seeds}")


if __name__ == "__main__":
    main()
