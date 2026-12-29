"""Why a forecast missed: the memory an agent had at its last exam (`trial --cases`). Judges nothing.

A forecast changes nothing in a life, so ways of forecasting can be compared afterwards on one and the same life: the
agent is built again from its memory (`rebuild`) and asked about the same exam. A tool of diagnosis; no learner
imports it.
"""

from .ideas import Ideas, flat_of, things_of
from .model import describe
from .second import carried_out


def told(seen: dict) -> list:
    """Every observation as (verb, inputs, what they became), in the order they were last made."""
    out = []
    for verb, flats in seen.items():
        for flat, description in flats.items():
            after = carried_out(things_of(flat), description)
            out.append([verb, list(flat), [None if t is None else list(t) for t in after]])
    return out


def recalled(observations: list) -> dict:
    seen: dict = {}
    for verb, flat, after in observations:
        before = things_of(tuple(flat))
        seen.setdefault(verb, {})[tuple(flat)] = describe(before, tuple(None if t is None else type(before[0])(*t)
                                                                      for t in after))
    return seen


def noted(agent, island, seed: int, tasks) -> dict:
    """What the agent held when it gave its forecasts: enough to give them again."""
    return {"parts": sorted(agent.parts), "seen": told(agent.model.seen), "other": told(agent.other.seen),
            "loud": sorted([verb, list(flat)] for verb, flat in agent.model.loud),
            "known": sorted(set(flat_of((thing,)) for thing in agent.known))}


def rebuild(seed: int, memory: dict) -> Ideas:
    agent = Ideas(seed, memory["parts"])
    agent.model.loud = {(verb, tuple(flat)) for verb, flat in memory["loud"]}
    agent.model.recall(recalled(memory["seen"]), {})
    agent.other.seen = recalled(memory["other"])
    agent.known = {things_of(tuple(flat))[0]: None for flat in memory["known"]}
    return agent
