"""Baselines that ACE must beat: a fixed hand-written rule, a memorizer and unguided random search.

Baselines never see the checker beyond the labelled examples they are given, exactly like the learner.
"""

from __future__ import annotations

import random
from collections.abc import Callable

from benchmarks.datasets import make_splits
from benchmarks.task_families import Task

from ace.program_learning.dsl import LIST, OP_ORDER, OPS, Call, DslError, Meter, Var, evaluate
from ace.program_learning.dsl.interpreter import ExecLimits
from ace.program_learning.dsl.ops import param_values

Predictor = Callable[[list[int]], int | list[int]]


def handwritten(task: Task) -> Predictor:
    """A fixed rule that does not learn: sorted copy for list tasks, the sum for int tasks."""
    def fixed(x: list[int]) -> int | list[int]:
        return sorted(x) if task.out_type == LIST else sum(x)

    return fixed


def memorizer(task: Task, seed: int, size: int = 40) -> Predictor:
    """Lookup table over the labelled training pool; an unseen input gets the empty answer."""
    table = {tuple(x): task.check(list(x)) for x in make_splits(task.name, seed, train=size).train}
    empty: int | list[int] = [] if task.out_type == LIST else 0
    return lambda x: table.get(tuple(x), empty)


def _random_expr(rng: random.Random, want: str, depth: int) -> Call | Var | None:
    if want == LIST and (depth == 0 or rng.random() < 0.25):
        return Var("x")
    choices = [name for name in OP_ORDER if OPS[name].result == want]
    spec = OPS[rng.choice(choices)]
    param = None
    if spec.param is not None:
        param = rng.choice(param_values(spec.param, (0, 1, 2, 3, -1)))
    args = []
    for arg_type in spec.arg_types:
        sub = _random_expr(rng, arg_type, depth - 1)
        if sub is None:
            return None
        args.append(sub)
    return Call(spec.name, param, tuple(args))


def random_search(task: Task, seed: int, samples: int, examples: int = 6) -> Predictor | None:
    """Sample random typed programs; keep the first that matches the labelled examples."""
    rng = random.Random(f"random_search:{task.name}:{seed}")
    train = [list(x) for x in make_splits(task.name, seed).train[:examples]]
    labelled = [(x, task.check(list(x))) for x in train]
    limits = ExecLimits()
    for _ in range(samples):
        expr = _random_expr(rng, task.out_type, rng.randint(1, 5))
        if expr is None:
            continue
        try:
            ok = all(evaluate(expr, {"x": tuple(x)}, None, Meter(5000), limits) in (y if isinstance(y, int) else tuple(y), )
                     for x, y in labelled)
        except DslError:
            continue
        if ok:
            def predictor(x: list[int], expr: Call | Var | None = expr) -> int | list[int]:
                assert expr is not None
                value = evaluate(expr, {"x": tuple(x)}, None, Meter(5000), limits)
                return value if isinstance(value, int) else list(value)
            return predictor
    return None
