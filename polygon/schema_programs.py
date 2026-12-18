"""Program schema library of the lab-schema-search generator (copied from Aether_Genesis
``scripts/lab_programs.py`` at the owner's request, MIT; last synced 2026-12-18 with Genesis 99c564c; the
original docstring follows unchanged).

Program schemas for Genesis's Aether_Lab adapter: search, no model, no generated text executed.

Added 2026-12-15 at the owner's request to widen Genesis's search as far as possible. The
library below was written by the assistant that maintains this repository; Genesis's search fills
each schema's holes (parameters, predicates, containers, return forms) and keeps only programs
that reproduce the lab's public examples and keep its declared properties. Reports must say that
solve-task programs come from this hand-written schema library, not from a learned skill.

Every candidate is a pair: the Python source that is submitted, and a trusted Python closure with
the same meaning that the adapter evaluates instead of the source. Generated source text is never
executed here; tests check that source and closure agree.

Schemas:
- speed (loop programs over the task's own names, calls and methods; membership tests use sets so
  that a candidate can be faster than the list-based baseline);
- window aggregate, longest run under a predicate, k-th order statistic, pair counting under a
  predicate, best contiguous segment, run encoding, longest subsequence under a predicate, bracket
  matching with inferred pairs, minimum count of items reaching a target, count of contiguous
  subarrays with a given sum (2026-12-18).

Constant harvesting (2026-12-18): parametric schemas use the small default range plus every
integer the task's public description states; programs that use a stated constant are tried
first. On the lab's tasks this opened 8 tasks the fixed range -5..5 could not express
(lis_gap_l0..l3, subarrays_to_l0..l2, pairs_summing_l3); a local run of the lab evaluator
accepted all 8 first picks.
"""

from __future__ import annotations

import ast
import itertools
import re
from collections.abc import Callable, Iterator
from typing import Any

Candidate = tuple[str, Callable[[list[int]], Any]]

SPEED_NODES = (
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
    ast.Subscript,
    ast.Assign,
    ast.AnnAssign,
    ast.For,
    ast.If,
    ast.Compare,
    ast.NotIn,
    ast.Attribute,
)
SOLVE_NODES = (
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
    ast.For,
    ast.While,
    ast.If,
    ast.Compare,
    ast.Eq,
    ast.NotEq,
    ast.Lt,
    ast.LtE,
    ast.Gt,
    ast.GtE,
    ast.In,
    ast.NotIn,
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
    ast.Attribute,
    ast.ListComp,
    ast.GeneratorExp,
    ast.comprehension,
)
RESERVED = {"values", "value", "int", "len", "list", "set", "sorted"}


def policy_ok(source: str, task: dict[str, Any]) -> bool:
    """Static check against the task's published policy (parsing only, never executing)."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return False
    if task.get("kind") == "speed":
        names = set(task.get("names") or [])
        calls = set(task.get("calls") or [])
        methods = {tuple(m) for m in task.get("methods") or []}
        for node in ast.walk(tree):
            if not isinstance(node, SPEED_NODES):
                return False
            if isinstance(node, ast.Name) and node.id not in names:
                return False
            if isinstance(node, ast.Compare) and not all(
                isinstance(o, ast.NotIn) for o in node.ops
            ):
                return False
            if isinstance(node, ast.Attribute) and not (
                isinstance(node.value, ast.Name) and (node.value.id, node.attr) in methods
            ):
                return False
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id not in calls
            ):
                return False
        return True
    calls = set(task.get("calls") or [])
    for node in ast.walk(tree):
        if not isinstance(node, SOLVE_NODES):
            return False
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id not in calls
        ):
            return False
    return True


# ---------------------------------------------------------------- speed: loop programs


def _containers(task: dict[str, Any]) -> list[tuple[str, str]]:
    """(name, kind) choices: a name can be a set when the task allows ``.add`` on it, a list when it
    allows ``.append``."""
    methods = {tuple(m) for m in task.get("methods") or []}
    out = []
    for name in sorted(set(task.get("names") or []) - RESERVED - {task.get("function")}):
        if (name, "add") in methods and "set" in (task.get("calls") or []):
            out.append((name, "set"))
        if (name, "append") in methods:
            out.append((name, "list"))
    return out


def _add(name: str, kind: str) -> str:
    return f"{name}.add(value)" if kind == "set" else f"{name}.append(value)"


def _new(kind: str) -> Callable[[], Any]:
    return set if kind == "set" else list


def _put(box: Any, kind: str, value: int) -> None:
    if kind == "set":
        box.add(value)
    else:
        box.append(value)


def _returns(
    name: str, kind: str, task: dict[str, Any]
) -> list[tuple[list[str], Callable[[Any], Any]]]:
    calls = set(task.get("calls") or [])
    methods = {tuple(m) for m in task.get("methods") or []}
    forms: list[tuple[list[str], Callable[[Any], Any]]] = []
    if task.get("output") == "int":
        if "len" in calls:
            forms.append(([f"return len({name})"], len))
        return forms
    if kind == "list":
        forms.append(([f"return {name}"], list))
        if (name, "sort") in methods:
            forms.append(([f"{name}.sort()", f"return {name}"], sorted))
    if "sorted" in calls:
        forms.append(([f"return sorted({name})"], sorted))
    if kind == "set" and "list" in calls:
        forms.append(([f"return list({name})"], list))
    return forms


def speed_programs(task: dict[str, Any]) -> Iterator[Candidate]:
    function = task["function"]
    boxes = _containers(task)
    sets = [b for b in boxes if b[1] == "set"]

    def render(inits: list[tuple[str, str]], body: list[str], after: list[str]) -> str:
        lines = [f"def {function}(values):"]
        lines += [f"    {n} = set()" if k == "set" else f"    {n} = []" for n, k in inits]
        lines += ["    for value in values:"] + [f"        {line}" for line in body]
        lines += [f"    {line}" for line in after]
        return "\n".join(lines) + "\n"

    # P1: collect first occurrences into A
    for a in sets:
        for ret, post in _returns(*a, task):

            def p1(values: list[int], a: tuple[str, str] = a, post: Any = post) -> Any:
                box = _new(a[1])()
                for value in values:
                    if value not in box:
                        _put(box, a[1], value)
                return post(box)

            body = [f"if value not in {a[0]}:", f"    {_add(*a)}"]
            yield render([a], body, ret), p1
    # P2: first occurrences into A, and also into an ordered result R
    for a, r in itertools.permutations(boxes, 2):
        if a[1] != "set" or r[0] == a[0]:
            continue
        for ret, post in _returns(*r, task):

            def p2(values: list[int], a=a, r=r, post=post) -> Any:
                seen, out = set(), _new(r[1])()
                for value in values:
                    if value not in seen:
                        seen.add(value)
                        _put(out, r[1], value)
                return post(out)

            body = [f"if value not in {a[0]}:", f"    {_add(*a)}", f"    {_add(*r)}"]
            yield render([a, r], body, ret), p2
    # P3: repeated values into B (second and later occurrences)
    for a, b in itertools.permutations(boxes, 2):
        if a[1] != "set" or b[0] == a[0]:
            continue
        for ret, post in _returns(*b, task):

            def p3(values: list[int], b=b, post=post) -> Any:
                seen, rep = set(), _new(b[1])()
                for value in values:
                    if value not in seen:
                        seen.add(value)
                    elif b[1] == "set" or value not in rep:
                        _put(rep, b[1], value)
                return post(rep)

            guard = b[1] == "list"
            body = [f"if value not in {a[0]}:", f"    {_add(*a)}", "else:"]
            if guard:
                body += [f"    if value not in {b[0]}:", f"        {_add(*b)}"]
            else:
                body += [f"    {_add(*b)}"]
            yield render([a, b], body, ret), p3
    # P4: repeated values into a set D and, in order, into a list R
    for a, d, r in itertools.permutations(boxes, 3):
        if a[1] != "set" or d[1] != "set" or r[1] != "list" or len({a[0], d[0], r[0]}) < 3:
            continue
        for ret, post in _returns(*r, task):

            def p4(values: list[int], post=post) -> Any:
                seen, done, out = set(), set(), []
                for value in values:
                    if value not in seen:
                        seen.add(value)
                    elif value not in done:
                        done.add(value)
                        out.append(value)
                return post(out)

            body = [
                f"if value not in {a[0]}:",
                f"    {_add(*a)}",
                "else:",
                f"    if value not in {d[0]}:",
                f"        {_add(*d)}",
                f"        {_add(*r)}",
            ]
            yield render([a, d, r], body, ret), p4
    # P5: first value seen twice (int output with a default of 0)
    if task.get("output") == "int":
        for a in sets:

            def p5(values: list[int]) -> Any:
                seen: set[int] = set()
                for value in values:
                    if value not in seen:
                        seen.add(value)
                    else:
                        return value
                return 0

            body = [f"if value not in {a[0]}:", f"    {_add(*a)}", "else:", "    return value"]
            yield render([a], body, ["return 0"]), p5
    # P6: values seen exactly once (second loop over the first-occurrence set)
    for a, b, r in itertools.permutations(boxes, 3):
        if a[1] != "set" or b[1] != "set" or len({a[0], b[0], r[0]}) < 3:
            continue
        for ret, post in _returns(*r, task):

            def p6(values: list[int], r=r, post=post) -> Any:
                seen, rep, out = set(), set(), _new(r[1])()
                for value in values:
                    if value not in seen:
                        seen.add(value)
                    else:
                        rep.add(value)
                for value in seen:
                    if value not in rep:
                        _put(out, r[1], value)
                return post(out)

            body = [f"if value not in {a[0]}:", f"    {_add(*a)}", "else:", f"    {_add(*b)}"]
            second = [
                f"for value in {a[0]}:",
                f"    if value not in {b[0]}:",
                f"        {_add(*r)}",
            ]
            yield render([a, b, r], body, second + ret), p6


# ---------------------------------------------------------------- solve: parametric schemas

PREDICATES: list[tuple[str, Callable[[int, int, int], bool], bool]] = [
    # (text with a/b and optional M, meaning, uses M)
    ("{a} < {b}", lambda a, b, m: a < b, False),
    ("{a} <= {b}", lambda a, b, m: a <= b, False),
    ("{a} > {b}", lambda a, b, m: a > b, False),
    ("{a} >= {b}", lambda a, b, m: a >= b, False),
    ("{a} == {b}", lambda a, b, m: a == b, False),
    ("{a} % {m} == {b} % {m}", lambda a, b, m: a % m == b % m, True),
    ("{a} + {b} == {m}", lambda a, b, m: a + b == m, True),
    ("{a} - {b} == {m}", lambda a, b, m: a - b == m, True),
    # 2026-12-18: "rises/falls by at least m" (no predicate could express the lis_gap tasks)
    ("{b} - {a} >= {m}", lambda a, b, m: b - a >= m, True),
    ("{a} - {b} >= {m}", lambda a, b, m: a - b >= m, True),
]
MODULI = range(2, 11)
TARGETS = range(-5, 6)
CONSTANT_LIMIT = 1000
_INT = re.compile(r"(?<![\w.])-?\d+(?!\w)(?!\.\d)")


def constants(task: dict[str, Any] | None) -> list[int]:
    """Constant harvesting (2026-12-18): the default small range plus every integer the task's
    public description states (pairs_summing_l3 needs 11, lis_gap_l3 needs 8, subarrays_to_l2
    needs -4; the fixed range -5..5 could never express them). Only the lab-published spec text
    is read; order is stable."""
    return list(TARGETS) + [value for value in stated(task) if value not in TARGETS]


def stated(task: dict[str, Any] | None) -> list[int]:
    """Integers the task's public description states, in order (no defaults)."""
    found: list[int] = []
    for match in _INT.findall(str((task or {}).get("description") or "")):
        value = int(match)
        if abs(value) <= CONSTANT_LIMIT and value not in found:
            found.append(value)
    return found


def mentions_stated(source: str, task: dict[str, Any] | None) -> bool:
    """True when the program uses a constant the description states (tie-break among
    consistent programs)."""
    tokens = set(_INT.findall(source))
    return any(str(value) in tokens for value in stated(task))


def _predicates(
    targets: list[int] | None = None,
) -> Iterator[tuple[str, Callable[[int, int], bool]]]:
    targets = list(TARGETS) if targets is None else targets
    for text, meaning, uses in PREDICATES:
        params = (MODULI if "%" in text else targets) if uses else [0]
        for m in params:
            yield (
                text.replace("{m}", str(m)),
                lambda a, b, meaning=meaning, m=m: meaning(a, b, m),
            )


def window_programs(function: str) -> Iterator[Candidate]:
    for w in range(1, 11):
        for agg in ("sum", "max", "min"):

            def brute(values: list[int], w=w, agg=agg) -> Any:
                if len(values) < w:
                    return 0
                f = {"sum": sum, "max": max, "min": min}[agg]
                return max(f(values[i : i + w]) for i in range(len(values) - w + 1))

            yield (
                f"def {function}(values):\n    if len(values) < {w}:\n        return 0\n"
                f"    return max({agg}(values[i:i + {w}]) for i in range(len(values) - {w} + 1))\n",
                brute,
            )
        sliding = (
            f"def {function}(values):\n    if len(values) < {w}:\n        return 0\n"
            f"    total = sum(values[:{w}])\n    best = total\n"
            f"    for i in range({w}, len(values)):\n"
            f"        total = total + values[i] - values[i - {w}]\n"
            "        if total > best:\n            best = total\n    return best\n"
        )

        def slide(values: list[int], w=w) -> Any:
            if len(values) < w:
                return 0
            total = sum(values[:w])
            best = total
            for i in range(w, len(values)):
                total = total + values[i] - values[i - w]
                best = max(best, total)
            return best

        yield sliding, slide


def run_programs(function: str, targets: list[int] | None = None) -> Iterator[Candidate]:
    for text, pred in _predicates(targets):
        cond = text.format(a="values[i - 1]", b="values[i]")
        source = (
            f"def {function}(values):\n    best = 0\n    run = 0\n"
            "    for i in range(len(values)):\n"
            f"        if i > 0 and {cond}:\n            run = run + 1\n"
            "        else:\n            run = 1\n"
            "        if run > best:\n            best = run\n    return best\n"
        )

        def longest(values: list[int], pred=pred) -> Any:
            best = run = 0
            for i in range(len(values)):
                run = run + 1 if i > 0 and pred(values[i - 1], values[i]) else 1
                best = max(best, run)
            return best

        yield source, longest


def kth_programs(function: str) -> Iterator[Candidate]:
    views = [
        ("sorted(set(values))", lambda v: sorted(set(v))),
        ("sorted(set(values))[::-1]", lambda v: sorted(set(v))[::-1]),
        ("sorted(values)", sorted),
        ("sorted(values)[::-1]", lambda v: sorted(v)[::-1]),
    ]
    for k in range(1, 11):
        for text, view in views:

            def kth(values: list[int], k=k, view=view) -> Any:
                ordered = view(values)
                return ordered[k - 1] if len(ordered) >= k else 0

            yield (
                f"def {function}(values):\n    ordered = {text}\n    if len(ordered) < {k}:\n"
                f"        return 0\n    return ordered[{k - 1}]\n",
                kth,
            )


def pair_programs(function: str, targets: list[int] | None = None) -> Iterator[Candidate]:
    for text, pred in _predicates(targets):
        cond = text.format(a="values[i]", b="values[j]")

        def pairs(values: list[int], pred=pred) -> Any:
            return sum(
                1
                for i in range(len(values))
                for j in range(i + 1, len(values))
                if pred(values[i], values[j])
            )

        yield (
            f"def {function}(values):\n    count = 0\n    for i in range(len(values)):\n"
            f"        for j in range(i + 1, len(values)):\n            if {cond}:\n"
            "                count = count + 1\n    return count\n",
            pairs,
        )


def segment_programs(function: str) -> Iterator[Candidate]:
    def kadane(values: list[int]) -> Any:
        if not values:
            return 0
        best = current = values[0]
        for value in values[1:]:
            current = max(value, current + value)
            best = max(best, current)
        return best

    yield (
        f"def {function}(values):\n    if len(values) == 0:\n        return 0\n"
        "    best = values[0]\n    current = values[0]\n    for value in values[1:]:\n"
        "        current = max(value, current + value)\n        best = max(best, current)\n"
        "    return best\n",
        kadane,
    )
    yield (
        f"def {function}(values):\n    if len(values) == 0:\n        return 0\n"
        "    return max(sum(values[i:j]) for i in range(len(values)) "
        "for j in range(i + 1, len(values) + 1))\n",
        kadane,
    )


def encode_programs(function: str) -> Iterator[Candidate]:
    modes = {
        "value,count": (
            "result.append(values[i])\n        result.append(j - i)",
            lambda v, n: [v, n],
        ),
        "count,value": (
            "result.append(j - i)\n        result.append(values[i])",
            lambda v, n: [n, v],
        ),
        "value": ("result.append(values[i])", lambda v, n: [v]),
        "count": ("result.append(j - i)", lambda v, n: [n]),
    }
    for emit, part in modes.values():

        def encode(values: list[int], part=part) -> Any:
            out: list[int] = []
            i = 0
            while i < len(values):
                j = i
                while j < len(values) and values[j] == values[i]:
                    j += 1
                out += part(values[i], j - i)
                i = j
            return out

        yield (
            f"def {function}(values):\n    result = []\n    i = 0\n    while i < len(values):\n"
            "        j = i\n        while j < len(values) and values[j] == values[i]:\n"
            f"            j = j + 1\n        {emit}\n        i = j\n    return result\n",
            encode,
        )


def subsequence_programs(function: str, targets: list[int] | None = None) -> Iterator[Candidate]:
    for text, pred in _predicates(targets):
        cond = text.format(a="values[j]", b="values[i]")

        def longest(values: list[int], pred=pred) -> Any:
            best = [1] * len(values)
            for i in range(len(values)):
                for j in range(i):
                    if pred(values[j], values[i]) and best[j] + 1 > best[i]:
                        best[i] = best[j] + 1
            return max(best) if best else 0

        yield (
            f"def {function}(values):\n    if len(values) == 0:\n        return 0\n"
            "    best = [1] * len(values)\n    for i in range(len(values)):\n"
            "        for j in range(i):\n"
            f"            if {cond} and best[j] + 1 > best[i]:\n"
            "                best[i] = best[j] + 1\n"
            "    return max(best)\n",
            longest,
        )


def bracket_programs(function: str) -> Iterator[Candidate]:
    codes = [1, 2, 3, 4]
    seen = set()
    for perm in itertools.permutations(codes):
        for size in (1, 2):
            pairs = tuple(sorted((perm[2 * i], perm[2 * i + 1]) for i in range(size)))
            if pairs in seen:
                continue
            seen.add(pairs)
            opens = [p[0] for p in pairs]
            closes = [p[1] for p in pairs]

            def balanced(values: list[int], opens=opens, closes=closes) -> Any:
                stack: list[int] = []
                for value in values:
                    if value in opens:
                        stack.append(value)
                    elif value in closes:
                        if not stack or opens[closes.index(value)] != stack.pop():
                            return 0
                    else:
                        return 0
                return 1 if not stack else 0

            lines = [f"def {function}(values):", "    stack = []", "    for value in values:"]
            lines += [f"        if value in {opens}:", "            stack.append(value)"]
            for o, c in pairs:
                lines += [
                    f"        elif value == {c}:",
                    f"            if len(stack) == 0 or stack.pop() != {o}:",
                    "                return 0",
                ]
            lines += [
                "        else:",
                "            return 0",
                "    if len(stack) == 0:",
                "        return 1",
                "    return 0",
            ]
            yield "\n".join(lines) + "\n", balanced


def target_programs(function: str) -> Iterator[Candidate]:
    def coins(values: list[int]) -> Any:
        if not values:
            return -1
        target = values[0]
        if target == 0:
            return 0
        if target < 0:
            return -1
        items = [v for v in values[1:] if v > 0]
        big = target + 1
        best = [0] + [big] * target
        for amount in range(1, target + 1):
            for item in items:
                if item <= amount and best[amount - item] + 1 < best[amount]:
                    best[amount] = best[amount - item] + 1
        return best[target] if best[target] < big else -1

    yield (
        f"def {function}(values):\n    if len(values) == 0:\n        return -1\n"
        "    target = values[0]\n    if target == 0:\n        return 0\n    if target < 0:\n"
        "        return -1\n    items = [v for v in values[1:] if v > 0]\n    big = target + 1\n"
        "    best = [0] + [big] * target\n    for amount in range(1, target + 1):\n"
        "        for item in items:\n"
        "            if item <= amount and best[amount - item] + 1 < best[amount]:\n"
        "                best[amount] = best[amount - item] + 1\n"
        "    if best[target] < big:\n        return best[target]\n    return -1\n",
        coins,
    )


def subarray_programs(function: str, targets: list[int] | None = None) -> Iterator[Candidate]:
    """Count of non-empty contiguous subarrays whose sum equals m (2026-12-18)."""
    for m in list(TARGETS) if targets is None else targets:

        def count(values: list[int], m=m) -> Any:
            seen = {0: 1}
            total = found = 0
            for value in values:
                total += value
                found += seen.get(total - m, 0)
                seen[total] = seen.get(total, 0) + 1
            return found

        yield (
            f"def {function}(values):\n    count = 0\n"
            "    for i in range(len(values)):\n        total = 0\n"
            "        for j in range(i, len(values)):\n            total = total + values[j]\n"
            f"            if total == {m}:\n                count = count + 1\n    return count\n",
            count,
        )


SOLVE_SCHEMAS: dict[str, Callable[..., Iterator[Candidate]]] = {
    "window": window_programs,
    "run": run_programs,
    "kth": kth_programs,
    "pairs": pair_programs,
    "segment": segment_programs,
    "encode": encode_programs,
    "subsequence": subsequence_programs,
    "brackets": bracket_programs,
    "target": target_programs,
    "subarray": subarray_programs,
}
PARAMETRIC = {"run", "pairs", "subsequence", "subarray"}


def programs(task: dict[str, Any]) -> Iterator[tuple[str, Candidate]]:
    """(schema, candidate) pairs for a task, in a fixed order; the caller filters them."""
    if task.get("kind") == "speed":
        for candidate in speed_programs(task):
            yield "speed-loop", candidate
        return
    if task.get("output") == "list":
        for candidate in encode_programs(task["function"]):
            yield "encode", candidate
        return
    targets = constants(task)
    for name, schema in SOLVE_SCHEMAS.items():
        if name == "encode":
            continue
        made = schema(task["function"], targets) if name in PARAMETRIC else schema(task["function"])
        for candidate in made:
            yield name, candidate
