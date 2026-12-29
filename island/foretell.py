"""Why a forecast missed: the memory an agent had at its last exam (`trial --cases`). Judges nothing.

A forecast changes nothing in a life, so ways of forecasting can be compared afterwards on one and the same life: the
agent is built again from its memory (`rebuild`) and asked about the same exam. A tool of diagnosis; no learner
imports it.

`python -m island.foretell lives.json` learns from lives on the islands of the childhood how much each signal of
`hindsight.py` counts, and writes `hindsight.json`.
"""

import argparse
import json
import math

from . import world as w
from .hindsight import NUMBERS, SIGNALS, errors, signals, surest, trust
from .ideas import Ideas, flat_of, things_of
from .model import describe
from .run import tasks_of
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


def steps(seed: int, memory: dict, tasks) -> list:
    """(signals, whether the guess was right) for every guessed step of the chains the agent would take."""
    agent, laws = rebuild(seed, memory), w.Island(seed).laws
    wrong, out = errors(agent.model), []
    for task in tasks:
        for verb, inputs, outcome in surest(agent, tuple(task.things), task.target) or ():
            if flat_of(inputs) not in agent.model.seen.get(verb, {}):
                right = outcome[: len(inputs)] == laws.apply(verb, *inputs)[: len(inputs)]
                out.append((signals(agent.model, wrong, verb, inputs, outcome), right))
    return out


def solve(matrix: list, vector: list) -> list:
    rows = [[*row, value] for row, value in zip(matrix, vector, strict=True)]
    for i in range(len(rows)):
        pivot = max(range(i, len(rows)), key=lambda r: abs(rows[r][i]))
        rows[i], rows[pivot] = rows[pivot], rows[i]
        for r in range(len(rows)):
            if r != i:
                factor = rows[r][i] / rows[i][i]
                rows[r] = [a - factor * b for a, b in zip(rows[r], rows[i], strict=True)]
    return [rows[i][-1] / rows[i][i] for i in range(len(rows))]


def logistic(samples: list, decay: float = 1e-4, rounds: int = 40) -> list[float]:
    """Bias and weights of a logistic regression, by Newton's method."""
    width = len(samples[0][0]) + 1
    held = [0.0] * width
    pull = [0.0] + [decay * len(samples)] * (width - 1)  # the bias is free
    for _ in range(rounds):
        gradient = [-pull[i] * held[i] for i in range(width)]
        curve = [[(pull[i] if i == j else 0.0) + (1e-9 if i == j else 0.0) for j in range(width)] for i in range(width)]
        for values, right in samples:
            row, share = [1.0, *values], trust(held, values)
            for i in range(width):
                gradient[i] += row[i] * (right - share)
                for j in range(width):
                    curve[i][j] += share * (1 - share) * row[i] * row[j]
        step = solve(curve, gradient)
        held = [h + s for h, s in zip(held, step, strict=True)]
        if math.fsum(s * s for s in step) < 1e-12:
            break
    return held


def main() -> None:
    from .trial import numbers  # trial imports this file

    parser = argparse.ArgumentParser()
    parser.add_argument("lives", help="lives.json of a series run with --cases")
    parser.add_argument("--seeds", default="101-124", help="the islands to learn from: those of the childhood")
    args = parser.parse_args()
    with open(args.lives, encoding="utf-8") as source:
        lives = json.load(source)
    chosen, samples = set(numbers(args.seeds)), []
    for life in lives:
        if life["seed"] in chosen and "failed" not in life:
            memory = life["exams"][max(life["exams"], key=int)]["behind"]
            samples += steps(life["seed"], memory, tasks_of(w.Island(life["seed"]), life["seed"]))
    learned = logistic(samples)
    told = {"from": f"islands {args.seeds}, {len(samples)} guessed steps", "bias": round(learned[0], 4),
            "weights": {name: round(value, 4) for name, value in zip(SIGNALS, learned[1:], strict=True)}}
    NUMBERS.write_text(json.dumps(told, indent=1) + "\n", encoding="utf-8")
    print(told)


if __name__ == "__main__":
    main()
