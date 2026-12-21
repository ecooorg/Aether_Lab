"""Meta-evolution of the lab proposer (ported from Evolution_Lab 4.99 with its corrections).

A strategy genome: prompt ``style``, how the ``parent`` is chosen among accepted candidates and how many
``inspirations`` are shown. Fitness counts only novel accepted candidates (published ledger), so replays earn nothing.
Thompson sampling over Beta(1 + novel, 1 + trials - novel); a mutant of the best strategy is tried with probability
MUTATION_RATE; no strategy may take more than MAX_SHARE of all trials once SHARE_FROM trials exist.
"""

from __future__ import annotations

import hashlib
import json
import random
from collections.abc import Iterable
from typing import Any

GENES: dict[str, tuple[Any, ...]] = {
    "style": ("plain", "refine_parent", "rethink", "crossover", "minimal"),
    "parent": ("best", "random", "none"),
    "inspirations": (0, 1, 2),
}
SEEDS = (
    {"style": "plain", "parent": "none", "inspirations": 0},
    {"style": "refine_parent", "parent": "best", "inspirations": 1},
    {"style": "rethink", "parent": "none", "inspirations": 2},
    {"style": "crossover", "parent": "random", "inspirations": 2},
)
STYLE_TEXT = {
    "plain": "Make the function faster while keeping exactly the same results.",
    "refine_parent": "Start from the parent implementation and make it faster with small targeted changes.",
    "rethink": "Choose a different algorithm or data structure than every implementation shown.",
    "crossover": "Combine the strongest ideas of the parent and the other implementations into one.",
    "minimal": "Prefer the shortest implementation that relies on the fastest allowed builtins.",
}
MUTATION_RATE = 0.25
MAX_SHARE = 0.35
SHARE_FROM = 100
MAX_POPULATION = 12


def valid(genome: object) -> bool:
    return (
        isinstance(genome, dict)
        and set(genome) == set(GENES)
        and all(genome[k] in v and type(genome[k]) is type(v[0]) for k, v in GENES.items())
    )


def strategy_id(genome: dict[str, Any]) -> str:
    return "s-" + hashlib.sha256(json.dumps(genome, sort_keys=True).encode()).hexdigest()[:10]


def stats(records: Iterable[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Per strategy from published lab records of the lab's own model generator."""
    table = {strategy_id(g): {"genome": dict(g), "trials": 0, "novel": 0, "accepted": 0} for g in SEEDS}
    for record in records:
        item = (record.get("generator") or {}).get("strategy")
        if not isinstance(item, dict) or not valid(item.get("genome")) or item.get("id") != strategy_id(item["genome"]):
            continue
        row = table.setdefault(item["id"], {"genome": dict(item["genome"]), "trials": 0, "novel": 0, "accepted": 0})
        if record.get("verdict") in ("accepted", "rejected"):
            row["trials"] += 1
            row["accepted"] += record["verdict"] == "accepted"
            row["novel"] += bool(record.get("novel")) and (record.get("generator") or {}).get("kind") != "reference"
    return dict(sorted(table.items()))


def choose(table: dict[str, dict[str, Any]], rng: random.Random) -> dict[str, Any]:
    population = dict(table) or {strategy_id(g): {"genome": dict(g), "trials": 0, "novel": 0} for g in SEEDS}
    if len(population) < MAX_POPULATION and rng.random() < MUTATION_RATE:
        best = max(population, key=lambda k: ((1 + population[k]["novel"]) / (2 + population[k]["trials"]), k))
        child = dict(population[best]["genome"])
        gene = rng.choice(sorted(GENES))
        child[gene] = rng.choice([v for v in GENES[gene] if v != child[gene]])
        return {"id": strategy_id(child), "genome": child, "how": f"mutant of {best}"}
    draws = {k: rng.betavariate(1 + r["novel"], 1 + r["trials"] - r["novel"]) for k, r in population.items()}
    total = sum(r["trials"] for r in population.values())
    eligible = [k for k in draws if total < SHARE_FROM or population[k]["trials"] <= MAX_SHARE * total] or list(draws)
    key = max(eligible, key=lambda k: (draws[k], k))
    return {"id": key, "genome": dict(population[key]["genome"]), "how": "thompson"}
