"""Saved moments: a life is kept in a file just before something happens, and goes on from there with other code.

    python -m island.moments grow --seeds 71001-71040 --part 0 --parts 12 --out moments
    python -m island.moments live --moments moments --set s1 --part 0 --parts 12 --out lives-0.json

Whether a rewritten piece of the agent (`pieces.py`) is better shows mostly after one event, such as a changed law.
All tries share the life before it, so that is lived once; each try then costs a day or two, not a week, and differs
from the others by nothing but its code. From every moment two ways are lived: one in which the law changes and one in
which it does not, for what helps in the first may do harm in the second. On the far island there is no such event: what
counts there is how fast it learns, so a life begins anew and lasts until the evening of the first day of a new season.

Islands used here are practice for good: nothing is judged on them. A file of moments is a pickle: only files that this
program made itself are ever read.
"""

import argparse
import gzip
import json
import math
import multiprocessing
import pickle
import time
from pathlib import Path

from . import far_run, pieces
from . import world as w
from .far_world import FarIsland
from .run import keeping, make, tasks_of

BASE = "own.present-0.theorist.barren+hard+hindsight+hunger+kin+letter+out+rested+stirred+blend+reader"
GROUNDS = {"law": (True, False), "far": (False,)}  # what is practised on -> the ways it is lived: with a change or not
FAR_LAST = 3  # the far island's second season begins on this day
LAST = 5  # the day after the change is the one that the replacement rule reads (`generation.shares`)


def grown(seed: int, learner: str = BASE, ground: str = "law") -> bytes:
    """A life up to the step before its law changes; on the far island a life not yet begun."""
    if ground == "far":
        island = FarIsland(seed, None)
        agent = far_run.make("learner", seed, island, learner)
        return gzip.compress(pickle.dumps((seed, 0, agent, island, island.senses())))
    island = w.Island(seed, "rule")
    agent, kept, senses = make("learner", seed, island, learner), None, island.senses()
    for step in range(1, island.change_at):
        senses = island.step(agent.act(senses))
        if step % w.DAY == 0:
            kept, _ = keeping(agent, island, seed, kept)
    return gzip.compress(pickle.dumps((seed, step, agent, island, senses)))


def solved(agent, island, seed: int, far: bool) -> float:
    """The exam's share of solved tasks (`all`) without the forecasts, which take twice as long and change no answer."""
    tasks = far_run.tasks_of(seed) if far else tasks_of(island, seed)
    laws = island.laws.after_the_turn() if far else island.laws
    return round(sum(task.solved_by(agent.attempt, laws) for task in tasks) / len(tasks), 3)


def went_on(moment: bytes, made: dict, change: bool = True, last: int = LAST, limit: float = math.inf) -> dict:
    """day -> share of the exam solved, from the moment on with these pieces. The kept copy that comes back when old
    tasks fall (`run.keeping`) is left out here: it does in one life of thirty and would take a quarter of the time.
    A life that takes more than `limit` seconds is broken off: code that makes the agent think for ever is no use."""
    seed, done, agent, island, senses = pickle.loads(gzip.decompress(moment))
    agent.rewrite(made)
    far = isinstance(island, FarIsland)
    if far:
        last = FAR_LAST
    elif not change:
        island.change = None
    exams, started = {}, time.monotonic()
    for step in range(done + 1, last * w.DAY + 1):
        senses = island.step(agent.act(senses))
        if step % 20 == 0 and time.monotonic() - started > limit:
            raise TimeoutError(f"more than {limit:.0f} seconds by step {step}")
        if step % w.DAY == 0:
            exams[step // w.DAY] = solved(agent, island, seed, far)
    return {"seed": seed, "change": change, "exams": exams, "seconds": round(time.monotonic() - started, 1)}


def _grow(job):
    seed, learner, folder = job
    (Path(folder) / f"{seed}.moment").write_bytes(grown(seed, learner))
    return seed


def _live(job):
    path, number, made, change = job
    try:
        return went_on(Path(path).read_bytes(), made, change) | {"number": number}
    except Exception as fault:  # a piece that breaks a life loses it, and nothing else
        return {"number": number, "seed": int(Path(path).stem), "change": change, "failed": repr(fault)}


def main() -> None:
    from .trial import numbers

    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("what", choices=("grow", "live"))
    parser.add_argument("--seeds")
    parser.add_argument("--learner", default=BASE)
    parser.add_argument("--moments", help="the folder of the moments to go on from")
    parser.add_argument("--set", help="a file of `piecesets`")
    parser.add_argument("--part", type=int, default=0)
    parser.add_argument("--parts", type=int, default=1)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    with multiprocessing.Pool() as pool:
        if args.what == "grow":
            Path(args.out).mkdir(parents=True, exist_ok=True)
            jobs = [(seed, args.learner, args.out) for seed in numbers(args.seeds)][args.part::args.parts]
            for seed in pool.imap_unordered(_grow, jobs):
                print("moment", seed, flush=True)
            return
        sets = json.loads((pieces.SETS / f"{args.set}.json").read_text(encoding="utf-8"))["pieces"]
        jobs = [(str(path), number, made, change) for path in sorted(Path(args.moments).glob("*.moment"))
                for number, made in enumerate(sets) for change in (True, False)][args.part::args.parts]
        out = []
        for told in pool.imap_unordered(_live, jobs):
            out.append(told)
            print(json.dumps(told), flush=True)
        Path(args.out).write_text(json.dumps(out), encoding="utf-8")


if __name__ == "__main__":
    main()
