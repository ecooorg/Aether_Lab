"""The bar of causes that act days later (goal 2), written on 30.12.2026 before any learner lived on this island.

`python -m island.late_judge lives.json ...`: files that `island.trial --island late` wrote. On the mean of the day-7
exam over 16 islands used by no life before:

* part `late` at least 0.75 (a guess among the four surfaces is right about one time in four);
* at least twice the share of the agent that forgets every night;
* a ripened thing fetched from the shelf on at least 14 of the 16 islands.

The bars of the far island are not changed and are not judged here.
"""

import json
import sys

from .far_judge import ISLANDS, mean

SEEDS = range(6001, 6001 + ISLANDS)


def bar(learner: list, forgetful: list) -> dict:
    late, lost = mean(learner, "late"), mean(forgetful, "late")
    fetched = sum("ripen" in life["found"] for life in learner)
    return {"late": late, "forgetting": lost, "islands with a ripened thing": fetched,
            "holds": late >= 0.75 and late >= 2 * lost and fetched >= 14}


def judged(lives: list, arm: str) -> list:
    chosen = sorted((life for life in lives if life["arm"] == arm), key=lambda life: life["seed"])
    if [life["seed"] for life in chosen] != list(SEEDS):
        raise ValueError(f"{arm}: one life on each of the islands {SEEDS[0]} to {SEEDS[-1]} is needed")
    if any(life.get("island") != "late" or life.get("change") or "7" not in life["exams"] for life in chosen):
        raise ValueError(f"{arm}: not a week on the unchanged island of late causes")
    return chosen


def marks(lives: list) -> dict:
    learner, forgetful = judged(lives, "learner"), judged(lives, "forgetful")
    if len({life["learner"] for life in learner + forgetful}) != 1:
        raise ValueError("the learner and the forgetting agent are not the same learner")
    out = {"learner": learner[0]["learner"], "bar": bar(learner, forgetful)}
    for arm, name in (("random", "floor"), ("told", "ceiling"), ("guesser", "guesser")):
        if any(life["arm"] == arm for life in lives):
            out[name] = bar(judged(lives, arm), forgetful)
    return out


def main() -> None:
    lives = []
    for path in sys.argv[1:]:
        with open(path, encoding="utf-8") as file:
            lives += json.load(file)
    print(json.dumps(marks(lives), indent=1))


if __name__ == "__main__":
    main()
