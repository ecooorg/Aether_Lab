"""The judge judged: `python -m island.judgecheck base.json planted.json --learner ideas.hard+hunger`.

`base.json` holds every life the judge needs of one learner, `planted.json` the lives of the same learner with planted
defects and of clean copies (`planted.py`), on the same islands. Told for every island: whether each defect failed its
own mark, and on which marks a clean copy came out otherwise than the original.

A defect that never undoes harm needs no life of its own: it is the learner without the kept copy (`unkept.harm`).
"""

import argparse
import json

from .judge import marks
from .planted import COPIES, DEFECTS

GROWTH = "7 growth"


def on_island(base: list, own: list, seed: int) -> dict:
    """The marks of one island with the learner's own lives taken from `own` and every control from `base`."""
    lives = [r for r in base if r["seed"] == seed and r["arm"] != "learner"]
    lives += [r for r in own if r["seed"] == seed and r["arm"] == "learner"]
    return {goal: passed for goal, (passed, _) in marks(lives).items()}


def harder_discovery(base: list, seed: int) -> bool | None:
    """Goal 6 against the agent with goals drawn by chance in place of the random one."""
    found = {r["arm"]: set(r["found"]) for r in base if r["seed"] == seed and not r["change"]}
    return bool(found["learner"] - found["aimless"]) if {"learner", "aimless"} <= set(found) else None


def check(base: list, planted: list, learner: str) -> dict:
    seeds = sorted({r["seed"] for r in base} & {r["seed"] for r in planted})
    truth = {seed: on_island(base, base, seed) for seed in seeds}
    told: dict = {"islands": len(seeds), "clean passes": {g: sum(bool(truth[s][g]) for s in seeds)
                                                         for g in truth[seeds[0]]}}
    for defect, goal in DEFECTS.items():
        own = [r for r in planted if r["learner"] == f"planted.{defect}.{learner}"]
        results = [on_island(base, own, seed)[goal] for seed in seeds]
        told[defect] = {"mark": goal, "caught": sum(passed is False for passed in results),
                        "not measured": results.count(None)}
    unkept = [r | {"arm": "learner"} for r in base if r["arm"] == "unkept" and r["change"] == "harm"]
    unkept += [r for r in base if r["arm"] == "learner" and r["change"] != "harm"]
    told["keeps-harm"] = {"mark": GROWTH, "caught": sum(on_island(base, unkept, s)[GROWTH] is False for s in seeds),
                          "not measured": 0}
    for copy in COPIES:
        own = [r for r in planted if r["learner"] == f"planted.{copy}.{learner}"]
        differs: dict = {}
        for seed in seeds:
            for goal, passed in on_island(base, own, seed).items():
                if passed is not None and passed != truth[seed][goal]:
                    differs[goal] = differs.get(goal, 0) + 1
        told[copy] = differs
    harder = [harder_discovery(base, seed) for seed in seeds]
    told["6 discovery against chance goals"] = sum(bool(h) for h in harder)
    return told


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("base")
    parser.add_argument("planted")
    parser.add_argument("--learner", required=True)
    args = parser.parse_args()
    loaded = []
    for path in (args.base, args.planted):
        with open(path, encoding="utf-8") as source:
            loaded.append([r for r in json.load(source) if "failed" not in r])
    base = [r for r in loaded[0] if r["learner"] == args.learner]
    print(json.dumps(check(base, loaded[1], args.learner), indent=1))


if __name__ == "__main__":
    main()
