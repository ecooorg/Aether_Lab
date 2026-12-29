"""What a series of `island.trial` says: `python -m island.compare lives.json [more.json] [--against ideas.]`

For every learner: the exam of day 7, the difference from another learner on the same islands with its 95% interval,
and, where the lives needed are there, on how many islands each bar of the judge would hold. It judges nothing.
"""

import argparse
import json
import random
import statistics

from .judge import _last, marks

DRAWS = 4000


def interval(differences: list[float]) -> tuple[float, float]:
    """95% interval of the mean, by drawing the islands again."""
    rng = random.Random(0)
    means = sorted(statistics.fmean(rng.choices(differences, k=len(differences))) for _ in range(DRAWS))
    return means[DRAWS // 40], means[-DRAWS // 40]


def bars_held(lives: list[dict]) -> dict[str, int]:
    """goal -> on how many islands its bar holds; goals whose lives are missing are left out."""
    held: dict[str, int] = {}
    for seed in sorted({r["seed"] for r in lives}):
        for goal, (passed, _) in marks([r for r in lives if r["seed"] == seed]).items():
            if passed is not None:
                held[goal] = held.get(goal, 0) + passed
    return held


def table(lives: list[dict], against: str) -> list[dict]:
    lives = [r for r in lives if "failed" not in r]
    learners = list(dict.fromkeys(r["learner"] for r in lives))
    shares = {name: {r["seed"]: _last(r)["all"] for r in lives
                     if r["learner"] == name and r["arm"] == "learner" and not r["change"]} for name in learners}
    rows = []
    for name in learners:
        both = [seed for seed in shares[name] if seed in shares.get(against, {})]
        differences = [shares[name][seed] - shares[against][seed] for seed in both]
        rows.append({
            "learner": name, "islands": len(shares[name]),
            "day7": statistics.fmean(shares[name].values()) if shares[name] else 0.0,
            "difference": statistics.fmean(differences) if differences else None,
            "interval": interval(differences) if differences else None,
            "bars": bars_held([r for r in lives if r["learner"] == name]),
        })
    return sorted(rows, key=lambda row: -row["day7"])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("files", nargs="+")
    parser.add_argument("--against", default="ideas.")
    args = parser.parse_args()
    lives = []
    for path in args.files:
        with open(path, encoding="utf-8") as source:
            lives += json.load(source)
    print(len(lives), "lives, failed:", sum("failed" in r for r in lives))
    for row in table(lives, args.against):
        low, high = row["interval"] or (0.0, 0.0)
        told = f"{row['difference']:+.3f} ({low:+.3f} to {high:+.3f})" if row["interval"] else "-"
        print(f"{row['day7']:.3f}  {told}  n={row['islands']}  {row['learner']}")
        for goal, held in row["bars"].items():
            print(f"        {held:3d} of {row['islands']}  {goal}")


if __name__ == "__main__":
    main()
