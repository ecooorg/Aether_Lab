"""The conveyor: one machine breeds, lives and selects without waiting for anyone (track E, step 1.7).

`python -m island.trial --conveyor 65 --learners finder.hard+hunger,finder.out --seeds 601 --out x.json`

`breeder.py` makes a generation and waits for all of it. Here the workers are never idle: as soon as there is room, the
next mixture is taken up, chosen from what has been lived so far, while others are still living. A mixture is lived on
four islands at a time, with the three lives the breeder reads. Its first visit is to the same four islands for every
mixture of every machine, so first visits compare like with like; each later visit is to four islands further on, so a
leader has to stay a leader on islands it was not chosen on. Every fourth pick is such a visit of a leader.
"""

import json
import os
import random
import time
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from pathlib import Path

from .breeder import ELITE, LIVES, PARENTS, genes, name, offspring, ranked

BLOCK = 4  # islands of one visit
AGAIN = 4  # every AGAIN-th pick visits a leader again
PAIRS = tuple((arm, None if change == "none" else change)
              for arm, change in (pair.split(".") for pair in LIVES.split(",")))


def pick(number: int, start: list, lived: list, visits: dict, rng: random.Random) -> str:
    """The mixture to visit next: the given ones first, then children of the best, now and then a leader again."""
    for mixture in start:
        if mixture not in visits:
            return mixture
    table = [m for m, _, _ in ranked(lived)] or start
    if number % AGAIN == 0:
        return min(table[:ELITE], key=lambda m: (visits.get(m, 0), table.index(m)))
    return offspring(table[:PARENTS], set(visits), rng, 1)[0]


def jobs_of(mixture: str, visit: int, first: int) -> list:
    seeds = range(first + BLOCK * visit, first + BLOCK * (visit + 1))
    return [(arm, seed, change, mixture, False, None, "near") for seed in seeds for arm, change in PAIRS]


def run(start: list, first: int, minutes: float, part: int, out: str, live, days: int,
        pool=None, workers: int | None = None, clock=time.monotonic) -> list:
    """Every life of this machine. `live` lives one job; visits under way when the time is up are finished."""
    workers = workers or os.cpu_count() or 1
    rng = random.Random(f"conveyor {part}")
    start = [name(genes(m)) for m in start]
    start = start[part % len(start):] + start[:part % len(start)]  # machines begin at different ones
    end = clock() + 60 * minutes
    visits: dict = {}
    lived: list = []  # lives of finished visits only: half a visit would look better than it is
    queue: list = []
    open_visits: dict = {}
    running: dict = {}
    everything: list = []
    number = 0
    with (pool or ProcessPoolExecutor(workers)) as executor:
        while True:
            while len(running) < 2 * workers:
                if not queue:
                    if clock() >= end:
                        break
                    number += 1
                    mixture = pick(number, start, lived, visits, rng)
                    visit = visits.get(mixture, 0)
                    visits[mixture] = visit + 1
                    jobs = [j[:5] + (days,) + j[6:] for j in jobs_of(mixture, visit, first)]
                    open_visits[number] = (len(jobs), [])
                    queue = [(number, j) for j in jobs]
                key, job = queue.pop(0)
                running[executor.submit(live, job)] = key
            if not running:
                return everything
            done, _ = wait(running, return_when=FIRST_COMPLETED)
            for future in done:
                key = running.pop(future)
                told = json.loads(json.dumps(future.result()))  # as it reads from a file: days are words
                everything.append(told)
                size, got = open_visits[key]
                got.append(told)
                if len(got) == size:
                    lived += got
                    del open_visits[key]
                    Path(out).write_text(json.dumps(everything), encoding="utf-8")
                    for mixture, (weakest, exam), count in ranked(lived)[:1]:
                        print(f"# visits {sum(visits.values())}: best {weakest:.2f} {exam:.3f} on {count}: {mixture}",
                              flush=True)
