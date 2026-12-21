"""Task family "solve" (plan phase L5): problems that need state, memory or planning, judged on correctness only.

A speed task asks for a faster version of a working baseline; a solve task gives only the contract and examples, and a
candidate is accepted when it is correct on hidden inputs drawn fresh for each evaluation run. Success is counted per
architecture: the first accepted candidate of a project on a task is ``novel``; later accepted variants are not, so
renaming variables earns nothing. The syntax policy is wider than for speed tasks (loops, arithmetic, comparisons,
comprehensions) but still has no imports, no attribute access except a few list/set methods, no dunder names and only
a small set of builtins.
"""

from __future__ import annotations

import ast
import random
from collections.abc import Callable

BUILTINS = {
    "len": len,
    "range": range,
    "min": min,
    "max": max,
    "sorted": sorted,
    "set": set,
    "list": list,
    "abs": abs,
    "enumerate": enumerate,
    "sum": sum,
    "reversed": reversed,
    "int": int,
    "bool": bool,
}
METHODS = frozenset({"append", "pop", "add", "extend", "sort", "discard"})
NODES = (
    ast.Module,
    ast.FunctionDef,
    ast.arguments,
    ast.arg,
    ast.Return,
    ast.Expr,
    ast.Constant,
    ast.Name,
    ast.Load,
    ast.Store,
    ast.Call,
    ast.List,
    ast.Tuple,
    ast.Subscript,
    ast.Slice,
    ast.Assign,
    ast.AugAssign,
    ast.AnnAssign,
    ast.For,
    ast.While,
    ast.If,
    ast.Break,
    ast.Continue,
    ast.Pass,
    ast.Compare,
    ast.Eq,
    ast.NotEq,
    ast.Lt,
    ast.LtE,
    ast.Gt,
    ast.GtE,
    ast.In,
    ast.NotIn,
    ast.Is,
    ast.IsNot,
    ast.BinOp,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.FloorDiv,
    ast.Mod,
    ast.UnaryOp,
    ast.USub,
    ast.Not,
    ast.BoolOp,
    ast.And,
    ast.Or,
    ast.IfExp,
    ast.Attribute,
    ast.ListComp,
    ast.GeneratorExp,
    ast.comprehension,
)
RULES = (
    "One function only, no imports, no helper functions, no lambda, no classes, no names starting with an "
    "underscore. Allowed: loops (for, while), if/else, assignments, arithmetic (+ - * // %), comparisons, "
    "and/or/not, list literals, tuples, subscripts and slices, list comprehensions and generator expressions. "
    "Builtins: " + ", ".join(sorted(BUILTINS)) + ". Methods: " + ", ".join(sorted(METHODS)) + ". Values are plain ints."
)


def check(tree: ast.Module, function: str) -> str | None:
    """Return a policy violation, or None. Nothing is executed."""
    body = [
        n
        for n in tree.body
        if not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str))
    ]
    if len(body) != 1 or not isinstance(body[0], ast.FunctionDef) or body[0].name != function:
        return f"source must contain exactly one function {function}(values)"
    if len(body[0].args.args) != 1 or body[0].decorator_list:
        return f"{function} must take exactly one parameter and have no decorators"
    outside = sorted({type(n).__name__ for n in ast.walk(tree) if not isinstance(n, NODES)})
    if outside:
        return "syntax outside the solve policy: " + ", ".join(outside[:5])
    assigned = {a.arg for a in body[0].args.args}
    for node in ast.walk(body[0]):
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            assigned.add(node.id)
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and not (node.value is None or type(node.value) in (int, bool, str)):
            return "only int, bool, None and docstring constants are allowed"
        if isinstance(node, ast.Constant) and type(node.value) is int and abs(node.value) > 10**6:
            return "integer constant too large"
        if isinstance(node, ast.Name):
            if node.id.startswith("_"):
                return f"name {node.id} is not allowed"
            if isinstance(node.ctx, ast.Load) and node.id not in assigned and node.id not in BUILTINS:
                return f"unknown name {node.id}"
        if isinstance(node, ast.Attribute) and (node.attr not in METHODS or not isinstance(node.value, ast.Name)):
            return f"attribute .{node.attr} is not allowed"
        if isinstance(node, ast.Call):
            callee = node.func
            if isinstance(callee, ast.Name) and callee.id not in BUILTINS:
                return f"call of {callee.id} is not allowed"
            if not isinstance(callee, ast.Name | ast.Attribute):
                return "only builtin and method calls are allowed"
            if node.keywords:
                return "keyword arguments are not allowed"
    return None


# ---- references (independent of any candidate) and hidden-input generators


def max_subarray_sum(values: list[int]) -> int:
    if not values:
        return 0
    best = current = values[0]
    for value in values[1:]:
        current = max(value, current + value)
        best = max(best, current)
    return best


def longest_increasing_run(values: list[int]) -> int:
    best = run = 0
    for index, value in enumerate(values):
        run = run + 1 if index and value > values[index - 1] else 1
        best = max(best, run)
    return best


def lis_length(values: list[int]) -> int:
    lengths: list[int] = []
    for i, value in enumerate(values):
        lengths.append(1 + max((lengths[j] for j in range(i) if values[j] < value), default=0))
    return max(lengths, default=0)


def balanced_brackets(values: list[int]) -> int:
    """1 = '(', 2 = ')', 3 = '[', 4 = ']'; any other value makes the sequence unbalanced."""
    stack: list[int] = []
    for value in values:
        if value in (1, 3):
            stack.append(value)
        elif value in (2, 4):
            if not stack or stack.pop() != value - 1:
                return 0
        else:
            return 0
    return 0 if stack else 1


def run_length_encode(values: list[int]) -> list[int]:
    out: list[int] = []
    for value in values:
        if out and out[-2] == value:
            out[-1] += 1
        else:
            out += [value, 1]
    return out


def min_coins(values: list[int]) -> int:
    """values[0] is the target, the rest are coin values (unlimited supply); -1 when impossible or empty."""
    if not values:
        return -1
    target, coins = values[0], [c for c in values[1:] if c > 0]
    if target < 0:
        return -1
    best = [0] + [-1] * target
    for amount in range(1, target + 1):
        options = [best[amount - c] for c in coins if c <= amount and best[amount - c] >= 0]
        best[amount] = 1 + min(options) if options else -1
    return best[target]


def _lists(low: int, high: int, longest: int) -> Callable[[random.Random], list[int]]:
    return lambda rng: [rng.randint(low, high) for _ in range(rng.randint(0, longest))]


def _brackets(rng: random.Random) -> list[int]:
    if rng.random() < 0.5:
        return [rng.randint(1, 4) for _ in range(rng.randint(0, 20))]
    out: list[int] = []
    for _ in range(rng.randint(0, 10)):  # a balanced sequence, sometimes nested
        pair = rng.choice([(1, 2), (3, 4)])
        out = [pair[0]] + out + [pair[1]] if rng.random() < 0.5 else out + [pair[0], pair[1]]
    return out


def _coins(rng: random.Random) -> list[int]:
    if rng.random() < 0.05:
        return []
    return [rng.randint(0, 40)] + [rng.randint(1, 12) for _ in range(rng.randint(0, 5))]


SPECS: tuple[tuple[str, str, str, Callable[[list[int]], object], Callable[[random.Random], list[int]]], ...] = (
    (
        "max_subarray_sum",
        "Largest sum of a non-empty contiguous slice; 0 for an empty list.",
        "int",
        max_subarray_sum,
        _lists(-20, 20, 60),
    ),
    (
        "longest_increasing_run",
        "Length of the longest strictly increasing contiguous run; 0 for an empty list.",
        "int",
        longest_increasing_run,
        _lists(-5, 5, 60),
    ),
    (
        "lis_length",
        "Length of the longest strictly increasing subsequence (not necessarily contiguous).",
        "int",
        lis_length,
        _lists(-30, 30, 60),
    ),
    (
        "balanced_brackets",
        "Codes 1='(' 2=')' 3='[' 4=']': return 1 if the sequence is balanced and properly nested, "
        "else 0; any other code makes it unbalanced.",
        "int",
        balanced_brackets,
        _brackets,
    ),
    (
        "run_length_encode",
        "Run-length encoding as a flat list [value, count, value, count, ...].",
        "list",
        run_length_encode,
        _lists(0, 3, 40),
    ),
    (
        "min_coins",
        "values[0] is a target amount, the rest are coin values with unlimited supply (ignore values <= 0): "
        "the minimum number of coins summing to the target, 0 for target 0, -1 if impossible or the list is empty.",
        "int",
        min_coins,
        _coins,
    ),
)


def small_exhaustive(domain: tuple[int, ...] = (-1, 0, 1, 2, 3, 4), longest: int = 3) -> list[list[int]]:
    """Every list up to ``longest`` values over a small domain (259 lists): boundary cases no sampler may miss."""
    import itertools

    out: list[list[int]] = []
    for length in range(longest + 1):
        out.extend(list(item) for item in itertools.product(domain, repeat=length))
    return out


def hidden_inputs(generate: Callable[[random.Random], list[int]], seed: int, count: int = 40) -> list[list[int]]:
    rng = random.Random(seed)
    return [[], [0]] + [generate(rng) for _ in range(count)]
