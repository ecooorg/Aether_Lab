"""The bars of the far island, fixed on 30.12.2026 (`README.md`, The far island), and the marks of judged lives.

`python -m island.far_judge floor.json learner.json`: every file is what `island.trial --island far` wrote. A bar holds
on the mean of the day-7 exam over the judged islands. It needs the learner and the forgetting agent on the same ones.
"""

import json
import sys

from .judge import EXACT

ISLANDS = 16
SEEDS = range(5001, 5001 + ISLANDS)  # used by no life before the judged series
REMEMBERED = 0.70  # of the tasks of the three seasons, and twice the forgetting agent
GOALS = {"2 Memory": ("memory", "causes", "out of date"), "6 Discovery": ("discovery",)}


def mean(lives: list, part: str) -> float:
    return sum(next(exam[part] for day, exam in life["exams"].items() if int(day) == 7) for life in lives) / len(lives)


def seasons(lives: list) -> float:
    return sum(mean(lives, part) for part in "ABC") / 3


def remembers(own: dict, forgetful: dict) -> bool | None:
    """The bar of memory on one island, for the rule of the generations (`generation.py`). None: the forgetting agent
    solves more than half, and twice that is more than there is."""
    old, lost = seasons([own]), seasons([forgetful])
    if lost > 0.5 + EXACT:
        return None
    return old >= REMEMBERED - EXACT and old >= 2 * lost - EXACT


def starts_by_itself(own: dict, chance: dict) -> bool | None:
    """The bar of initiative on one island, for the generations after the tenth (Owner, 1.1.2027): at most half the
    errors of its copy with chance goals, as on the first island, over the tasks of the three seasons (the other parts
    need the kiln and the bog). None: that copy makes no error, and there is nothing to halve."""
    left, its = 1 - seasons([own]), 1 - seasons([chance])
    if its <= EXACT:
        return None
    return left <= its / 2 + EXACT and own["owner_touches"] == 0


def waits(own: dict) -> bool:
    """The bar of causes in time on one island: half of the tasks that need the bog, which works for half a day."""
    return mean([own], "steep") >= 0.50 - EXACT


def discovers(own: dict) -> bool:
    """The bar of discovery on one island: it lit the kiln, learned from the bog, solves half of the kiln's tasks."""
    return {"kiln", "tan"} <= set(own["found"]) and mean([own], "smelt") >= 0.50 - EXACT


def bars(learner: list, forgetful: list) -> dict:
    """Each bar with what was measured and whether it holds."""
    held = sum("kiln" in life["found"] and "tan" in life["found"] for life in learner)  # lit one, learnt from the other
    old, lost = seasons(learner), seasons(forgetful)
    stale, forgot = mean(learner, "stale"), mean(forgetful, "stale")
    return {
        "memory": {"A+B+C": old, "forgetting": lost, "holds": old >= REMEMBERED and old >= 2 * lost},
        "causes": {"steep": mean(learner, "steep"), "holds": mean(learner, "steep") >= 0.50},
        "discovery": {"islands with kiln and bog": held, "smelt": mean(learner, "smelt"),
                      "holds": held >= 14 and mean(learner, "smelt") >= 0.50},
        "out of date": {"stale": stale, "forgetting": forgot, "holds": stale >= 0.75 and stale >= 1.5 * forgot},
    }


def judged(lives: list, arm: str) -> list:
    chosen = sorted((life for life in lives if life["arm"] == arm), key=lambda life: life["seed"])
    if [life["seed"] for life in chosen] != list(SEEDS):
        raise ValueError(f"{arm}: one life on each of the islands {SEEDS[0]} to {SEEDS[-1]} is needed")
    if any(life.get("island") != "far" or life.get("change") or "7" not in life["exams"] for life in chosen):
        raise ValueError(f"{arm}: not a week on the unchanged far island")
    return chosen


def marks(lives: list) -> dict:
    learner, forgetful = judged(lives, "learner"), judged(lives, "forgetful")
    if len({life["learner"] for life in learner + forgetful}) != 1:
        raise ValueError("the learner and the forgetting agent are not the same learner")
    out = {"learner": learner[0]["learner"], "bars": bars(learner, forgetful)}
    out["goals"] = {goal: all(out["bars"][bar]["holds"] for bar in names) for goal, names in GOALS.items()}
    for arm, name in (("random", "floor"), ("told", "ceiling")):
        if any(life["arm"] == arm for life in lives):
            out[name] = bars(judged(lives, arm), forgetful)
    out["exam, all parts"] = {arm: mean(judged(lives, arm), "all") for arm in sorted({life["arm"] for life in lives})}
    return out


def main() -> None:
    lives = []
    for path in sys.argv[1:]:
        with open(path, encoding="utf-8") as file:
            lives += json.load(file)
    print(json.dumps(marks(lives), indent=1))


if __name__ == "__main__":
    main()
