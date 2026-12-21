"""Neutral task registry. A task is a pure function over a list of integers with a slow lab-owned baseline, an
independent reference, a syntax policy for candidates and benchmark input sets.

Ported from Evolution_Lab 4.99 (targets.py), minus four tasks that were exact behavioural copies of ``dedupe_stable``
and cost 22.5% of the 48-hour trial without one accepted candidate.
"""

from __future__ import annotations

import ast
import hashlib
import json
import random
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from . import curriculum, solve_tasks

TASK_ID = re.compile(r"^[a-z][a-z0-9_]{0,40}$")
BASELINES = Path(__file__).with_name("baselines")
BASE_NODES = (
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
BUILTINS = {"sorted": sorted, "set": set, "list": list, "int": int, "len": len}
MAX_SOURCE_BYTES = 8192
MAX_SOURCE_LINES = 200


class PolicyError(ValueError):
    """A candidate source breaks the task's syntax policy. Nothing was executed."""


@dataclass(frozen=True)
class Policy:
    names: frozenset[str]
    calls: frozenset[str]
    methods: frozenset[tuple[str, str]]


@dataclass(frozen=True)
class Task:
    id: str
    description: str
    function: str
    output: str  # "list" or "int"
    reference: Callable[[list[int]], object]
    policy: Policy
    no_regression_sets: tuple[str, ...] = ()
    kind: str = "speed"  # "speed": beat a working baseline; "solve": be correct (phase L5)
    inputs: Callable[[random.Random], list[int]] | None = None  # solve tasks: hidden input generator
    family: str = ""  # generated tasks (curriculum.py): family and level of the difficulty ladder
    level: int = 0

    def baseline_source(self) -> str:
        if self.kind == "solve":  # no working baseline is given: the contract and examples are the task
            empty = "[]" if self.output == "list" else "0"
            return f'def {self.function}(values):\n    """{self.description}"""\n    return {empty}\n'
        return (BASELINES / f"{self.id}.py").read_text(encoding="utf-8")

    def examples(self, count: int = 4) -> list[dict[str, object]]:
        if self.inputs is None:
            return []
        rng = random.Random(7)
        return [
            {"input": x, "output": self.reference(list(x))}
            for x in ([[3, 1, 2]] + [self.inputs(rng) for _ in range(count - 1)])
        ]

    def digest(self) -> str:
        """Identity of the task as judged: baseline text, policy and acceptance exceptions."""
        body = {
            "id": self.id,
            "function": self.function,
            "output": self.output,
            "baseline": self.baseline_source(),
            "names": sorted(self.policy.names),
            "calls": sorted(self.policy.calls),
            "methods": sorted(map(list, self.policy.methods)),
            "no_regression_sets": list(self.no_regression_sets),
        }
        if self.kind != "speed":  # speed-task digests stay as they were before L5
            body["kind"] = self.kind
            body["examples"] = self.examples()
            if self.family:  # generated levels differ only in their parameter; fixed solve digests stay as in 0.6.0
                body["description"] = self.description
        return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()

    def safe_builtins(self) -> dict[str, object]:
        if self.kind == "solve":
            return dict(solve_tasks.BUILTINS)
        return {name: BUILTINS[name] for name in self.policy.names if name in BUILTINS}


def _policy(names: set[str], calls: set[str], methods: set[tuple[str, str]]) -> Policy:
    return Policy(frozenset(names), frozenset(calls), frozenset(methods))


def _first_repeat(values: list[int]) -> int:
    return next((v for i, v in enumerate(values) if v in values[:i]), 0)


REGISTRY: dict[str, Task] = {
    t.id: t
    for t in (
        Task(
            "unique_sorted",
            "Sorted unique integers.",
            "unique_sorted",
            "list",
            lambda v: sorted(set(v)),
            _policy(
                {"unique_sorted", "values", "result", "value", "sorted", "set", "list", "int"},
                {"sorted", "set", "list"},
                {("result", "append"), ("result", "sort")},
            ),
        ),
        Task(
            "dedupe_stable",
            "Remove duplicates, keep first-occurrence order.",
            "dedupe_stable",
            "list",
            lambda v: list(dict.fromkeys(v)),
            _policy(
                {"dedupe_stable", "values", "result", "seen", "value", "set", "list", "int"},
                {"set", "list"},
                {("result", "append"), ("seen", "add")},
            ),
        ),
        Task(
            "count_distinct",
            "Number of distinct integers.",
            "count_distinct",
            "int",
            lambda v: len(set(v)),
            _policy(
                {"count_distinct", "values", "result", "value", "set", "list", "len", "int"},
                {"set", "list", "len"},
                {("result", "append")},
            ),
            no_regression_sets=("dense_duplicates",),
        ),
        Task(
            "duplicates_sorted",
            "Sorted distinct values that occur more than once.",
            "duplicates_sorted",
            "list",
            lambda v: sorted({x for x in v if v.count(x) > 1}),
            _policy(
                {"duplicates_sorted", "values", "value", "seen", "result", "set", "sorted", "list", "int"},
                {"set", "sorted", "list"},
                {("seen", "append"), ("seen", "add"), ("result", "append"), ("result", "add"), ("result", "sort")},
            ),
        ),
        Task(
            "first_repeat",
            "The first value already seen earlier in the list (0 if none).",
            "first_repeat",
            "int",
            _first_repeat,
            _policy(
                {"first_repeat", "values", "value", "seen", "set", "list", "int"},
                {"set", "list"},
                {("seen", "append"), ("seen", "add")},
            ),
        ),
        Task(
            "singles_sorted",
            "Sorted values that occur exactly once.",
            "singles_sorted",
            "list",
            lambda v: sorted(x for x in v if v.count(x) == 1),
            _policy(
                {"singles_sorted", "values", "value", "seen", "repeated", "result", "set", "sorted", "list", "int"},
                {"set", "sorted", "list"},
                {
                    ("seen", "append"),
                    ("seen", "add"),
                    ("repeated", "append"),
                    ("repeated", "add"),
                    ("result", "append"),
                    ("result", "sort"),
                },
            ),
        ),
        Task(
            "count_repeated",
            "How many distinct values occur more than once.",
            "count_repeated",
            "int",
            lambda v: len({x for x in v if v.count(x) > 1}),
            _policy(
                {"count_repeated", "values", "value", "seen", "result", "set", "len", "list", "int"},
                {"set", "len", "list"},
                {("seen", "append"), ("seen", "add"), ("result", "append"), ("result", "add")},
            ),
        ),
        Task(
            "repeated_in_order",
            "Distinct repeated values in the order of their second occurrence.",
            "repeated_in_order",
            "list",
            lambda v: list(dict.fromkeys(x for i, x in enumerate(v) if x in v[:i])),
            _policy(
                {"repeated_in_order", "values", "value", "seen", "done", "result", "set", "list", "int"},
                {"set", "list"},
                {("seen", "append"), ("seen", "add"), ("done", "add"), ("result", "append")},
            ),
        ),
    )
}

SOLVE_POLICY = Policy(frozenset(), frozenset(solve_tasks.BUILTINS), frozenset())
for _id, _description, _output, _reference, _inputs in solve_tasks.SPECS:
    REGISTRY[_id] = Task(_id, _description, _id, _output, _reference, SOLVE_POLICY, kind="solve", inputs=_inputs)
for _level in curriculum.levels():
    REGISTRY[_level.task_id] = Task(
        _level.task_id,
        _level.description,
        _level.task_id,
        _level.output,
        _level.reference,
        SOLVE_POLICY,
        kind="solve",
        inputs=_level.inputs,
        family=_level.family,
        level=_level.level,
    )


def open_ids(records: list[dict[str, object]]) -> set[str]:
    """Tasks offered to generators now: every fixed task plus the unlocked levels of the generated families."""
    return {t.id for t in REGISTRY.values() if not t.family} | curriculum.unlocked(records)  # type: ignore[arg-type]


def get(task_id: str) -> Task:
    if not TASK_ID.match(str(task_id)) or task_id not in REGISTRY:
        raise KeyError(f"unknown task {task_id!r}")
    return REGISTRY[task_id]


def check_source(source: str, task: Task) -> ast.Module:
    """Size limits and the task's AST allowlist. Nothing is executed."""
    if "\x00" in source:
        raise PolicyError("source contains a NUL byte")
    if len(source.encode("utf-8", "replace")) > MAX_SOURCE_BYTES or source.count("\n") + 1 > MAX_SOURCE_LINES:
        raise PolicyError("source is too large")
    try:
        tree = ast.parse(source, filename="candidate.py", mode="exec")
    except SyntaxError as error:
        raise PolicyError(f"syntax error: {error.msg}") from None
    if task.kind == "solve":
        problem = solve_tasks.check(tree, task.function)
        if problem:
            raise PolicyError(problem)
        return tree
    body = [
        n
        for n in tree.body
        if not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str))
    ]
    if len(body) != 1 or not isinstance(body[0], ast.FunctionDef):
        raise PolicyError("source must contain exactly one function")
    if body[0].name != task.function or len(body[0].args.args) != 1:
        raise PolicyError(f"source must define {task.function}(values)")
    outside = sorted({type(n).__name__ for n in ast.walk(tree) if not isinstance(n, BASE_NODES)})
    if outside:
        raise PolicyError("syntax outside the safe subset: " + ", ".join(outside[:5]))
    for node in ast.walk(tree):
        if isinstance(node, ast.Name) and node.id not in task.policy.names:
            raise PolicyError(f"name outside the policy: {node.id}")
        if isinstance(node, ast.Attribute) and (
            not isinstance(node.value, ast.Name) or (node.value.id, node.attr) not in task.policy.methods
        ):
            raise PolicyError("disallowed attribute")
        if isinstance(node, ast.Call) and not (
            isinstance(node.func, ast.Name)
            and node.func.id in task.policy.calls
            or isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and (node.func.value.id, node.func.attr) in task.policy.methods
        ):
            raise PolicyError("disallowed call")
    return tree


def load(source: str, task: Task) -> Callable[[list[int]], object]:
    """Compile a checked source with restricted builtins. Candidates are loaded only inside the isolated child."""
    tree = check_source(source, task)
    namespace: dict[str, object] = {"__builtins__": task.safe_builtins()}
    exec(compile(tree, "candidate.py", "exec"), namespace)  # noqa: S102 - AST-allowlisted, restricted builtins
    function = namespace[task.function]
    assert callable(function)
    return function  # type: ignore[return-value]
