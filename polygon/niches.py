"""Structural niches of accepted candidates (MAP-Elites style archive, 0.7.0).

A niche is a coarse description of a program's shape: how many loops, whether it uses a set, sorting, a comprehension,
a while loop, and its length. The proposer shows one elite from each of several niches instead of the same best few,
and tells the model which niches are already occupied, so new candidates spread over shapes instead of repeating one.
"""

from __future__ import annotations

import ast


def niche(source: str) -> str:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return "unparsable"
    nodes = list(ast.walk(tree))
    loops = sum(isinstance(n, ast.For | ast.While) for n in nodes)
    names = {n.id for n in nodes if isinstance(n, ast.Name)}
    lines = len([line for line in source.strip().splitlines() if line.strip()])
    parts = [
        f"loops={min(loops, 2)}",
        "set" if "set" in names else "noset",
        "sort"
        if {"sorted"} & names or any(isinstance(n, ast.Attribute) and n.attr == "sort" for n in nodes)
        else "nosort",
        "comp" if any(isinstance(n, ast.ListComp | ast.GeneratorExp) for n in nodes) else "nocomp",
        "while" if any(isinstance(n, ast.While) for n in nodes) else "for",
        "short" if lines <= 3 else "medium" if lines <= 8 else "long",
    ]
    return "/".join(parts)


def elites(sources: list[tuple[float, str]]) -> dict[str, tuple[float, str]]:
    """Best (score, source) per niche; ``sources`` are (score, source) pairs."""
    best: dict[str, tuple[float, str]] = {}
    for score, source in sources:
        key = niche(source)
        if key not in best or score > best[key][0]:
            best[key] = (score, source)
    return best
