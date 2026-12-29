"""Why a forecast missed: what stood behind every forecast of a life's last exam (`trial --cases`). Judges nothing.

For each task: the surest chain the agent saw, how each of its steps was known (seen or guessed, what other opinions
of the same memory say about it) and, from the judge's side, which step was wrong. A tool of diagnosis; no learner
imports it.
"""

import random

from .bench import act, operations
from .ideas import Near, mark
from .third import Raised

WORLDS = 15  # models that each fit another part of what the agent saw
SHARE = 0.7


def chains(agent, things, target, depth=3):
    """The walk of `Second.chains` with the whole chain kept: (chance, operations)."""
    stack, best = [(tuple(things), 1.0, (), 0)], {}
    while stack:
        bench, chance, path, done = stack.pop()
        for operation in operations(bench):
            verb, *slots = operation
            outcome = agent.apply(verb, *(bench[s] for s in slots))
            after = tuple(act(list(bench), operation, lambda *_, o=outcome: o))
            if after == bench:
                continue
            likely = chance * outcome[3]
            if target in after:
                yield likely * 0.85**done, (*path, operation)
            elif done + 1 < depth and likely > best.get(after, 0.05):
                best[after] = likely
                stack.append((after, likely, (*path, operation), done + 1))


def reaches(model, things, target, path) -> bool:
    """Whether `model` says that the acts of `path` end with `target` on the bench."""
    bench = list(things)
    for operation in path:
        verb, *slots = operation
        if any(bench[s] is None for s in slots):
            return False
        bench = act(bench, operation, model.predict)
    return target in bench


def opinions(agent, seed: int) -> list:
    """Models of the same memory, each from another part of it."""
    rng = random.Random(f"foretell {seed}")
    made = []
    for _ in range(WORLDS):
        seen = {verb: {flat: told for flat, told in flats.items() if rng.random() < SHARE}
                for verb, flats in agent.model.seen.items()}
        made.append(Raised(agent.scale).recall({verb: flats for verb, flats in seen.items() if flats}, {}))
    return made


def records(agent, island, seed: int, tasks) -> list[dict]:
    worlds = opinions(agent, seed)
    near = Near(agent.scale)
    near.seen = agent.model.seen
    pairs = {(thing.colour, thing.shape) for thing in agent.known}
    out = []
    for task in tasks:
        things, target = tuple(task.things), task.target
        found = list(chains(agent, things, target))
        record = {"depth": task.depth, "unseen": task.unseen, "now": agent.forecast(things, target),
                  "chains": len(found), "firsts": len({path[0] for _, path in found}), "steps": []}
        if found:
            chance, path = max(found, key=lambda c: c[0])
            record["chance"] = chance
            record["worlds"] = sum(reaches(m, things, target, path) for m in worlds) / WORLDS
            record["tree"] = reaches(agent.other, things, target, path)
            record["near"] = reaches(near, things, target, path)
            bench = list(things)
            for operation in path:
                verb, *slots = operation
                inputs = tuple(bench[s] for s in slots)
                told = agent.apply(verb, *inputs)
                truth = island.laws.apply(verb, *inputs)
                flat = tuple(value for thing in inputs for value in thing)
                record["steps"].append({
                    "verb": verb, "sure": told[3], "seen": flat in agent.model.seen.get(verb, {}),
                    "support": agent.support.get(mark(agent.model, verb, inputs), 0),
                    "worlds": sum(m.predict(verb, *inputs)[:2] == told[:2] for m in worlds) / WORLDS,
                    "tree": agent.other.predict(verb, *inputs)[:2] == told[:2],
                    "near": near.predict(verb, *inputs)[:2] == told[:2],
                    "new_pair": any((t.colour, t.shape) not in pairs for t in inputs),
                    "missed": agent.missed[verb],
                    "right": told[: len(inputs)] == truth[: len(inputs)], "law": truth[2],
                })
                bench = act(bench, operation, lambda *_, o=told: o)
        out.append(record)
    return out
