"""Islands held of each bar, agent by agent, over whatever lives it is given: the table to read a series by.

`python -m island.report store/assembled-*/lives.json`

`judge` answers pass or fail for one agent; this counts, for every agent in the files, the islands each bar was held on,
and names the marks `judge` passes where all the arms were lived. A bar no life was lived for is left out.
"""

import argparse
import json
from pathlib import Path

from . import breeder, judge, rating


def counts(lives: list[dict]) -> dict:
    """agent -> {"islands", "exam", "held": {bar: (held, measured)}, "passed": [marks of `judge`]}."""
    by: dict = {}
    for r in lives:
        if "failed" not in r and "learner" in r:
            by.setdefault(rating.agent(r["learner"]), {})[r["arm"], r.get("change"), r["seed"]] = r
    out = {}
    for who, own in by.items():
        held: dict = {}
        exams = []
        for seed in sorted({s for arm, change, s in own if arm == "learner" and not change}):
            life = own["learner", None, seed]
            exams.append(life["exams"][max(life["exams"], key=int)]["all"])
            values = dict(zip(rating.BARS, breeder.held(life, own.get(("learner", "rule", seed)),
                                                        own.get(("aimless", None, seed))), strict=True))
            beside = [own.get((arm, change, seed)) for arm, change in rating.BESIDE]
            if all(beside):
                values |= {bar: got for bar, (got, _) in zip(rating.FULL, rating.rest(life, *beside), strict=True)}
            for bar, value in values.items():
                if value is not None:
                    got, of = held.get(bar, (0, 0))
                    held[bar] = got + bool(value), of + 1
        if exams:
            passed = [goal for goal, (ok, _) in judge.marks(list(own.values())).items() if ok]
            out[who] = {"islands": len(exams), "exam": sum(exams) / len(exams), "held": held, "passed": passed}
    return out


def written(table: dict) -> str:
    lines = []
    for who, row in sorted(table.items(), key=lambda x: -x[1]["exam"]):
        lines.append(f"{rating.NAMES.get(who, who)}  ({row['islands']} islands, exam {row['exam']:.3f})")
        lines.append("  " + "  ".join(f"{bar} {got}/{of}" for bar, (got, of) in row["held"].items()))
        lines.append("  marks passed: " + (", ".join(row["passed"]) or "none"))
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("lives", nargs="+")
    lives = [r for path in parser.parse_args().lives for r in json.loads(Path(path).read_text(encoding="utf-8"))]
    print(written(counts(lives)))


if __name__ == "__main__":
    main()
