"""Why an agent failed a task of its last exam: `python -m island.doctor --learner ideas.hard --seeds 24001-24016`.

The doctor is the assistant's tool, not a part of any agent: it reads the laws. A failed task is taken against one
shortest true chain of acts, and against what the agent holds at that moment:

* `law not met`     a step of the chain needs a law no act in the agent's memory has shown;
* `foretold wrong`  every law was met, but the agent says something else would come of a step;
* `wrong shortcut`  the agent foretells the whole true chain, yet went another way that it wrongly believed;
* `not found`       the agent foretells the whole true chain and was never wrong in what it tried: its search missed it.

Another true chain may exist, so the first two say what stood in the way of this one.
"""

import argparse
import json
import multiprocessing
from collections import Counter

from .bench import act, plan
from .physics import Thing
from .run import life
from .trial import numbers

CAUSES = ("law not met", "foretold wrong", "wrong shortcut", "not found")


def things_of(flat: tuple) -> list[Thing]:
    return [Thing(*flat[i : i + 3]) for i in range(0, len(flat), 3)]


def met_laws(agent, laws) -> Counter:
    """How often each law is in the agent's memory."""
    return Counter(law for verb, flats in agent.model.seen.items() for flat in flats
                   if (law := laws.apply(verb, *things_of(flat))[2]))


def went(agent, task, laws) -> str:
    """For a task whose true chain the agent foretells: was it led astray, or did it not find the way?"""
    bench = list(task.things)
    for left in range(task.budget, 0, -1):
        verb, *slots = operation = agent.attempt(tuple(bench), task.target, left)
        inputs = [bench[s] for s in slots]
        if tuple(agent.apply(verb, *inputs)[: len(inputs)]) != tuple(laws.apply(verb, *inputs)[: len(inputs)]):
            return "wrong shortcut"
        bench = act(bench, operation, laws.apply)
    return "not found"


def cause(agent, task, laws, met: Counter) -> tuple[str, str, int]:
    """(cause, law of the step that stood in the way or '', how often that law was met)."""
    bench, wrong = list(task.things), None
    for verb, *slots in plan(task.things, task.target, laws.apply, task.depth):
        inputs = [bench[s] for s in slots]
        *outcome, law = laws.apply(verb, *inputs)
        if law and not met[law]:
            return "law not met", law, 0
        if wrong is None and tuple(agent.apply(verb, *inputs)[: len(inputs)]) != tuple(outcome[: len(inputs)]):
            wrong = (law or "nothing happens", met[law])
        bench = act(bench, (verb, *slots), laws.apply)
    if wrong:
        return "foretold wrong", *wrong
    return went(agent, task, laws), "", 0


def diagnose(agent, island, seed: int, set_) -> dict:
    """Called before the attempts of the last exam (`watch` of `run.exam`); leaves the agent's dice as they were."""
    dice = agent.exam_rng.getstate()
    met, told = met_laws(agent, island.laws), []
    for task in set_:
        agent.exam_rng.setstate(dice)
        if task.solved_by(agent.attempt, island.laws):
            continue
        agent.exam_rng.setstate(dice)
        name, law, often = cause(agent, task, island.laws, met)
        told.append({"cause": name, "law": law, "met": often, "depth": task.depth, "unseen": task.unseen})
    agent.exam_rng.setstate(dice)
    return {"tasks": len(set_), "failed": told}


def seen_in(job: tuple) -> dict:
    seed, change, learner = job
    result = life("learner", seed, change, learner=learner, watch=diagnose)
    behind = result["exams"][max(result["exams"])]["behind"]
    return {"seed": seed, "change": change, "tasks": behind["tasks"], "failed": behind["failed"]}


def told_of(lives: list[dict]) -> str:
    failed = [f for life_ in lives for f in life_["failed"]]
    tasks = sum(life_["tasks"] for life_ in lives)
    lines = [f"{len(lives)} lives, {len(failed)} of {tasks} tasks failed ({len(failed) / tasks:.3f})"]
    for name in CAUSES:
        mine = [f for f in failed if f["cause"] == name]
        if not mine:
            continue
        laws = ", ".join(f"{law} {n}" for law, n in Counter(f["law"] for f in mine if f["law"]).most_common(5))
        often = sorted(f["met"] for f in mine if f["met"])
        middle = f"; law met {often[len(often) // 2]} times (median)" if often else ""
        lines.append(f"  {name}: {len(mine)} ({len(mine) / len(failed):.2f}); unseen {sum(f['unseen'] for f in mine)}, "
                     f"depth 1-3 {[sum(f['depth'] == d for f in mine) for d in (1, 2, 3)]}"
                     f"{'; laws: ' + laws if laws else ''}{middle}")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--learner", required=True)
    parser.add_argument("--seeds", default="24001-24016")
    parser.add_argument("--change", default="none", choices=("none", "body", "rule"))
    parser.add_argument("--out")
    args = parser.parse_args()
    change = None if args.change == "none" else args.change
    with multiprocessing.Pool() as pool:
        lives = pool.map(seen_in, [(seed, change, args.learner) for seed in numbers(args.seeds)], chunksize=1)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as out:
            json.dump(lives, out)
    print(f"# {args.learner}, seeds {args.seeds}, change {args.change}")
    print(told_of(lives))


if __name__ == "__main__":
    main()
