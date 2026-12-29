"""What the ideas of `ideas.py` carry from childhood: `python -m island.breeding` writes `ideas.json`.

`capital`   how far each kind of mind could be trusted, from replaying lives on islands 101 to 118;
`dies`      how often a forecast turned out wrong, by how sure it was, how much of it was new and whether the two views
            agreed;
`children`  for every kind of result of an act: how many later first-time results came from the thing it made;
`hard`      where to look, learned on those islands and on islands bred to be hard: of 16 sets of laws the six with the
            most surprise are kept, crossed and changed, three times over.
"""

import json
import multiprocessing
import random

from . import world as w
from .childhood import GROWN_ON, grow, lived, surprise
from .ideas import FLOOR, TABLES, Market, bucket, signature
from .model import Model
from .physics import VERBS
from .third import SCALE, Third


def life_under(job) -> list[tuple]:
    """A life of the third learner on an island whose laws were set by the breeder."""
    seed, laws = job
    island, agent, log = w.Island(seed), Third(seed), []
    if laws:
        island.laws.hardness, island.laws.thermal, island.laws.nature = map(list, laws)
    note = agent.note

    def keep(verb, old, new):
        log.append((verb, old, new))
        note(verb, old, new)

    agent.note = keep
    senses = island.senses()
    for _ in range(w.WEEK * w.DAY):
        senses = island.step(agent.act(senses))
    return log


def replay(log) -> tuple[dict, list, list]:
    """Live a childhood again: final capital, (bucket, wrong) of every first forecast, (verb, result, children)."""
    market, other, forecasts, results, maker = Market(), Model(), [], [], {}
    market.capital = {verb: [0.25] * 4 for verb in VERBS}
    for verb, old, new in log:
        if not market.tried(verb, *old):
            told = market.predict(verb, *old)
            same = told[:2] == other.predict(verb, *old)[:2]
            forecasts.append((bucket(told[3], market.uncovered(verb, *old), same), told[:len(old)] != new))
            if new != old:
                for parent in {maker[thing] for thing in old if thing in maker}:
                    results[parent][2] += 1
                results.append([verb, signature(old, new), 0])
                for thing in new:
                    if thing is not None and thing not in old:
                        maker.setdefault(thing, len(results) - 1)
        market.note(verb, old, new)
        other.note(verb, old, new)
    return market.capital, forecasts, results


def mean_loss(log) -> float:
    told = [surprise((log, verb, SCALE[verb])) for verb in VERBS]
    return sum(t[0] for t in told) / max(1, sum(t[1] for t in told))


def breed(pool, rounds: int = 3, size: int = 16, kept: int = 6) -> list[list]:
    rng, told = random.Random("breeder"), []
    laws = [None] * size
    for generation in range(rounds):
        seeds = [201 + size * generation + n for n in range(size)]
        logs = pool.map(life_under, list(zip(seeds, laws, strict=True)), chunksize=1)
        for seed, own, log in zip(seeds, laws, logs, strict=True):
            drawn = w.Laws(seed)
            told.append((mean_loss(log), own or (drawn.hardness, drawn.thermal, drawn.nature), log))
        told = sorted(told, key=lambda t: -t[0])[:size]
        print("hardest", [round(t[0], 2) for t in told[:kept]], "mean", round(sum(t[0] for t in told) / len(told), 3),
              flush=True)
        laws = []
        for _ in range(size):
            mother, father = rng.sample(told[:kept], 2)
            child = [list(rng.choice(pair)) for pair in zip(mother[1], father[1], strict=True)]
            part = rng.choice(child)
            i, j = rng.sample(range(len(part)), 2)
            part[i], part[j] = part[j], part[i]
            laws.append(tuple(child))
    return [log for *_, log in told]


def main() -> None:
    out: dict = {}
    with multiprocessing.Pool() as pool:
        logs = pool.map(lived, GROWN_ON, chunksize=1)
        told = pool.map(replay, logs, chunksize=1)
        out["capital"] = {}
        for verb in VERBS:
            means = [sum(t[0][verb][k] for t in told) / len(told) for k in range(4)]
            out["capital"][verb] = [round(max(FLOOR, m), 3) for m in means]
        fates: dict = {}
        for _, forecasts, _ in told:
            for place, wrong in forecasts:
                fates.setdefault(place, []).append(wrong)
        out["dies"] = {place: round((sum(f) + 0.5) / (len(f) + 1), 3) for place, f in sorted(fates.items())}
        families: dict = {}
        for _, _, results in told:
            for verb, kind, children in results:
                families.setdefault((verb, kind), []).append(children)
        most = max(sum(c) / (len(c) + 2) for c in families.values())
        out["children"] = {verb: {kind: round(sum(c) / (len(c) + 2) / most, 3)
                                  for (v, kind), c in sorted(families.items()) if v == verb} for verb in VERBS}
        print(json.dumps({k: out[k] for k in ("capital", "dies")}), flush=True)
        hard = breed(pool)
        out["hard"] = {verb: [[list(key), size] for key, size in grow(pool, logs + hard, verb).items()]
                       for verb in VERBS}
        print({verb: [k for k in out["hard"][verb] if k[1]] for verb in VERBS}, flush=True)
    TABLES.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
