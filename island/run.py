"""Lives and their measures. `python -m island.run --seeds 1001 1002 --out result.json`"""

import argparse
import json
import multiprocessing
import random
import time

from . import pieces, proposed, rules
from . import world as w
from .agents import Explorer, Random, Told
from .bench import plan, ranking_score, tasks
from .finder import Finder
from .ideas import Ideas
from .keeper import Keeper
from .planted import planted
from .rules import Ruled
from .second import Second
from .theorist import Pathfinder, Theorist
from .third import Third
from .voyager import Voyager

ARMS = ("random", "told", "learner", "forgetful", "unguarded", "aimless", "rote", "unkept")
CHANGES = ("none", "body", "rule", "harm")
ALLOWED_FALL = 0.05


LEARNERS = {"first": Explorer, "second": Second, "third": Third, "voyager": Voyager, "keeper": Keeper}
_made: dict = {}


def raised_by(learner: str):
    """The class named by `first`, `second`, `third`, or `ideas.` with switches of `ideas.py` joined by `+`;
    `planted.<defect>.` before a name plants a defect in it (`planted.py`), `changed.<name>.` a proposed change."""
    if learner.startswith("planted."):
        _, defect, base = learner.split(".", 2)
        return planted(defect, raised_by(base))
    if learner.startswith("changed."):  # changed.<name>.ideas.a+b: a proposed change before the parts of `Ideas`
        _, name, base = learner.split(".", 2)
        parts = [part for part in base.removeprefix("ideas.").split("+") if part]
        made = type(name, (proposed.load(name), Ideas), {})
        return lambda seed, made=made, parts=parts, **kinds: made(seed, parts, **kinds)
    if learner.startswith("ruled."):  # ruled.<round-number>.ideas.a+b: the agent with a kept set of rules (`rules.py`)
        _, name, base = learner.split(".", 2)
        told, parts = rules.load(name), [part for part in base.removeprefix("ideas.").split("+") if part]
        return lambda seed, told=told, parts=parts, **kinds: Ruled(seed, told, parts, **kinds)
    if learner.startswith("own."):  # own.<set-number>.theorist.a+b: pieces of its code rewritten (`pieces.py`)
        _, name, family, *rest = learner.split(".", 3)
        made, told = pieces.OWN[family.capitalize()], pieces.load(name) if name != "present-0" else {}
        parts = [part for part in "".join(rest).split("+") if part]
        return lambda seed, made=made, told=told, parts=parts, **kinds: made(seed, parts, told, **kinds)
    for family, raised in (("ideas.", Ideas), ("finder.", Finder), ("theorist.", Theorist),
                           ("pathfinder.", Pathfinder)):
        if learner.startswith(family):
            parts = [part for part in learner.removeprefix(family).split("+") if part]
            return lambda seed, raised=raised, parts=parts, **kinds: raised(seed, parts, **kinds)
    return LEARNERS[learner]


def tasks_of(island: w.Island, seed: int) -> list:
    """The exam of a world is the same every day: it is built once and kept (building it took half of a life)."""
    laws = island.laws
    key = (seed, *laws.hardness, *laws.thermal, *laws.nature, laws.toxic, *sorted(island.held))
    if key not in _made:
        _made[key] = tasks(laws, seed, island.held)
    return _made[key]


def make(arm: str, seed: int, island: w.Island, learner: str = "first"):
    if arm == "random":
        return Random(seed)
    if arm == "told":
        return Told(seed, island.laws)
    return raised_by(learner)(seed, memory=arm != "forgetful", noise_guard=arm != "unguarded",
                              goals="chance" if arm == "aimless" else "own", rote=arm == "rote")


def old_tasks(agent, island: w.Island, seed: int) -> float:
    """A fixed set of the judge's own, apart from the measured exam, so that the exam is not worn by the keeping."""
    set_ = tasks_of(island, seed + 10**6)
    return sum(t.solved_by(agent.attempt, island.laws) for t in set_) / len(set_)


def keeping(agent, island, seed, kept):
    """Keep what the agent holds now, unless old tasks fell: then give the kept copy back. (kept, undone)"""
    now = old_tasks(agent, island, seed)
    if kept is not None:
        held = agent.keep()
        agent.restore(kept)
        before = old_tasks(agent, island, seed)
        if now < before - ALLOWED_FALL:
            return kept, True
        agent.restore(held)
    return agent.keep(), False


def exam(agent, island: w.Island, seed: int, watch=None) -> dict:
    """The forecasts are all given before the first attempt. `watch` notes what stood behind them (diagnosis)."""
    set_ = tasks_of(island, seed)
    forecasts = [agent.forecast(tuple(t.things), t.target) for t in set_]
    behind = watch(agent, island, seed, set_) if watch else None
    passed = [t.solved_by(agent.attempt, island.laws) for t in set_]

    def share(keep):
        chosen = [p for t, p in zip(set_, passed, strict=True) if keep(t)]
        return round(sum(chosen) / len(chosen), 3) if chosen else None

    def laws_needed(task):
        bench, used = list(task.things), set()
        for verb, *slots in plan(task.things, task.target, island.laws.apply, task.depth):
            first, second, law = island.laws.apply(verb, *(bench[s] for s in slots))
            used.add(law)
            for slot, thing in zip(slots, (first, second), strict=False):
                bench[slot] = thing
        return used

    early = {law for law, step in island.found.items() if step < w.DAY}
    if behind is not None:
        behind |= {"forecasts": forecasts, "passed": passed}
    return ({"behind": behind} if behind is not None else {}) | {
        "all": share(lambda t: True), "familiar": share(lambda t: not t.unseen), "unseen": share(lambda t: t.unseen),
        "depth": [share(lambda t, d=d: t.depth == d) for d in (1, 2, 3)],
        "day1_laws": share(lambda t: laws_needed(t) <= early),
        "ranking": ranking_score(forecasts, passed),
        "ranking_by_simplicity": ranking_score([-t.depth for t in set_], passed),
    }


def life(arm: str, seed: int, change: str | None = None, days: int = w.WEEK, day_steps: int | None = None,
         learner: str = "first", watch=None) -> dict:
    started = time.monotonic()
    island = w.Island(seed, None if change == "harm" else change)
    harm_at = 4 * (day_steps or w.DAY) + (day_steps or w.DAY) // 2  # the middle of day 5
    kept, undone = None, []
    agent = make(arm, seed, island, learner)
    steps = days * (day_steps or w.DAY)
    senses, exams, noticed = island.senses(), {}, None
    for step in range(1, steps + 1):
        senses = island.step(agent.act(senses))
        if change == "harm" and step == harm_at and isinstance(agent, Explorer):
            agent.harm(random.Random(seed))
        if noticed is None and agent.changed:
            noticed = step
        if step % (day_steps or w.DAY) == 0:
            day = step // (day_steps or w.DAY)
            if arm not in ("random", "told", "forgetful", "unkept"):
                kept, went_back = keeping(agent, island, seed, kept)
                undone += [day] if went_back else []
            exams[day] = exam(agent, island, seed, watch if day == days else None)
    return {
        "arm": arm, "seed": seed, "change": change, "exams": exams, "found": sorted(island.found),
        "noise_share": round(island.noise_steps / steps, 4), "owner_touches": island.touched,
        "collapses": island.collapses, "noticed_at": noticed,
        "changed_at": island.change_at if change in ("body", "rule") else harm_at if change else None,
        "undone_on_days": undone, "seconds": round(time.monotonic() - started, 1),
    } | ({"told": agent.report()} if isinstance(agent, Ideas) else {})


def _life(job):
    return life(*job[:3], learner=job[3])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--arms", nargs="+", default=list(ARMS), choices=ARMS)
    parser.add_argument("--changes", nargs="+", default=["none"], choices=CHANGES)
    parser.add_argument("--learner", default="first", choices=sorted(LEARNERS), help="who lives in the learner's place")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    jobs = [(a, s, None if c == "none" else c, args.learner)
            for c in args.changes for a in args.arms for s in args.seeds]
    with multiprocessing.Pool() as pool:
        results = []
        for result in pool.imap(_life, jobs):
            results.append(result)
            last = result["exams"][max(result["exams"])]
            print(result["arm"], result["seed"], result["change"], "all", last["all"], "unseen", last["unseen"],
                  "laws", len(result["found"]), "noise", result["noise_share"], "touch", result["owner_touches"],
                  "s", result["seconds"], flush=True)
    with open(args.out, "w", encoding="utf-8") as out:
        json.dump(results, out, indent=1)


if __name__ == "__main__":
    main()
