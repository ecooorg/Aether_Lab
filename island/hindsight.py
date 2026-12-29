"""How far to trust a chain: what the agent's own memory says about every step it only guesses (switch `hindsight`).

The surest chain stays the one the third learner takes; only the forecast changes. A step seen before is all but
certain. A guessed step is judged by four things the memory can answer: how often guesses about such inputs were wrong
when the memory is lived through again in its own order, how often each of the values has taken part in such an effect,
how much of the memory about these features agrees, and how much memory there is at all. How much each counts was
learned on the islands of the childhood (`python -m island.foretell`); those numbers carry no law.
"""

import json
import math
from pathlib import Path

from .bench import act, operations
from .model import describe
from .physics import Thing
from .second import carried_out, merge, quiet
from .third import Raised

NUMBERS = Path(__file__).with_name("hindsight.json")
SIGNALS = ("err", "lit", "agree", "n", "two")
KNOWN, NO_CHAIN = 0.99, 0.02


def weights(path: Path = NUMBERS) -> list[float] | None:
    """The bias and one number for each of `SIGNALS`; None before they were learned."""
    if not path.exists():
        return None
    told = json.loads(path.read_text(encoding="utf-8"))
    return [told["bias"], *(told["weights"][name] for name in SIGNALS)]


WEIGHTS = weights()


def surest(agent, things, target, depth: int = 3):
    """The chain of `Second.chains` with the highest chance, kept whole: [(verb, inputs, outcome)], or None."""
    stack, best, found, most = [(tuple(things), 1.0, (), 0)], {}, None, -1.0
    while stack:
        bench, chance, path, done = stack.pop()
        for operation in operations(bench, agent.acts):
            verb, *slots = operation
            inputs = tuple(bench[s] for s in slots)
            outcome = agent.apply(verb, *inputs)
            after = tuple(act(list(bench), operation, lambda *_, o=outcome: o))
            if after == bench:
                continue
            likely = chance * outcome[3]
            chain = (*path, (verb, inputs, outcome))
            if target in after:
                if likely * 0.85**done > most:
                    found, most = chain, likely * 0.85**done
            elif done + 1 < depth and likely > best.get(after, 0.05):
                best[after] = likely
                stack.append((after, likely, chain, done + 1))
    return found


def errors(model: Raised) -> dict:
    """(verb, literal) -> [wrong, all]: the memory lived through again, each case guessed before it is told."""
    out: dict = {}
    again = Raised(model.scale)
    for verb, flats in model.seen.items():
        for flat, told in flats.items():
            things = tuple(Thing(*flat[i:i + 3]) for i in range(0, len(flat), 3))
            guess = again.predict(verb, *things)[: len(things)]
            wrong = guess != (things if quiet(told) else carried_out(things, told))
            for key, _ in model.counting(verb, flat):
                count = out.setdefault((verb, key), [0, 0])
                count[0] += wrong
                count[1] += 1
            again.seen.setdefault(verb, {})[flat] = told
            again._trees.pop(verb, None)
            again._cache.clear()
    return out


def holds(flat: tuple, key: tuple) -> bool:
    half = len(key) // 2
    return all(flat[place] == value for place, value in zip(key[:half], key[half:], strict=True))


def signals(model: Raised, wrong: dict, verb: str, inputs: tuple, outcome: tuple) -> list[float]:
    """The values of `SIGNALS` for one guessed step."""
    flat = tuple(value for thing in inputs for value in thing)
    keys = model.counting(verb, flat)
    whole = sum(size for _, size in keys)
    memory = model.seen.get(verb, {})
    changes = outcome[: len(inputs)] != inputs
    err = agree = count = 0.0
    for key, size in keys:
        same = other = 0
        for seen, told in memory.items():
            if holds(seen, key):
                if quiet(told) != changes:
                    same += 1
                else:
                    other += 1
        missed, met = wrong.get((verb, key), (0, 0))
        err += size * (missed + 0.3) / (met + 1.5)
        agree += size * (same + 0.5) / (same + other + 1)
        count += size * (same + other)
    taken = 3  # nothing comes of it: there is no part to have taken
    if changes:
        effect = describe(inputs, outcome[: len(inputs)])
        parts = [sum(seen[place] == value and not quiet(told) and merge(told, effect) is not None
                     for seen, told in memory.items())
                 for place, value in enumerate(flat) if model.scale[verb].get((place,), 0.0)]
        taken = min(parts, default=0)
    return [err / whole, math.log1p(taken), agree / whole, math.log1p(count / whole), float(len(inputs) == 2)]


def trust(numbers: list[float], values: list[float]) -> float:
    score = numbers[0] + sum(w * v for w, v in zip(numbers[1:], values, strict=True))
    return 1 / (1 + math.exp(-max(-30.0, min(30.0, score))))


def forecast(agent, numbers: list[float], wrong: dict, things, target) -> float:
    chain = surest(agent, things, target)
    if chain is None:
        return NO_CHAIN
    chance = 1.0
    for verb, inputs, outcome in chain:
        flat = tuple(value for thing in inputs for value in thing)
        known = flat in agent.model.seen.get(verb, {})
        chance *= KNOWN if known else trust(numbers, signals(agent.model, wrong, verb, inputs, outcome))
    return chance
