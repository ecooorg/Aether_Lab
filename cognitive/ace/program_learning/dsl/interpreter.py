"""Deterministic, resource-bounded interpreter for the ACE DSL.

The interpreter is the only way candidate skills are executed. It never calls ``eval``, ``exec``, ``compile``
or any host facility; every step is metered against an explicit budget.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Protocol

from .nodes import Const, Expr, Var, depth, parse_text, size
from .ops import INT, LIST, MAX_ABS, MAX_LIST, OPS, EvalError, ResourceError, TypeCheckError
from .typecheck import infer

Value = int | tuple[int, ...]


@dataclass(frozen=True)
class ExecLimits:
    max_steps: int = 20_000
    max_input_len: int = 256
    max_nodes: int = 64
    max_depth: int = 24
    max_skill_depth: int = 3


@dataclass
class Meter:
    limit: int
    steps: int = 0

    def charge(self, amount: int) -> None:
        self.steps += amount
        if self.steps > self.limit:
            raise ResourceError("step budget exhausted")


class SkillLike(Protocol):
    program: "Program"


@dataclass(frozen=True)
class Program:
    """A typed program: parameters (name, type) and a body expression."""

    params: tuple[tuple[str, str], ...]
    body: Expr
    result: str = field(default="")

    @staticmethod
    def parse(text: str, params: tuple[tuple[str, str], ...] = (("x", LIST),)) -> "Program":
        return Program(params, parse_text(text))


def _bounded(value: int) -> int:
    """Inputs obey the same integer range as every operation result (|value| <= MAX_ABS)."""
    if abs(value) > MAX_ABS:
        raise EvalError("integer out of range")
    return value


def _freeze(value: Any, expected: str) -> Value:
    if expected == INT:
        if isinstance(value, bool) or not isinstance(value, int):
            raise TypeCheckError("expected an int")
        return _bounded(value)
    if isinstance(value, (list, tuple)) and all(isinstance(v, int) and not isinstance(v, bool) for v in value):
        return tuple(_bounded(v) for v in value)
    raise TypeCheckError("expected a list of ints")


def thaw(value: Value) -> int | list[int]:
    return value if isinstance(value, int) else list(value)


def check_limits(program: Program, limits: ExecLimits) -> None:
    if size(program.body) > limits.max_nodes or depth(program.body) > limits.max_depth:
        raise ResourceError("program exceeds node or depth limits")


def evaluate(expr: Expr, env: Mapping[str, Value], skills: Mapping[str, SkillLike] | None, meter: Meter,
             limits: ExecLimits, skill_depth: int = 0) -> Value:
    if isinstance(expr, Var):
        return env[expr.name]
    if isinstance(expr, Const):
        return expr.value
    values = [evaluate(argument, env, skills, meter, limits, skill_depth) for argument in expr.args]
    meter.charge(1 + sum(len(v) for v in values if isinstance(v, tuple)))
    if expr.op.startswith("@"):
        if skill_depth >= limits.max_skill_depth:
            raise ResourceError("skill nesting too deep")
        skill = (skills or {}).get(expr.op[1:])
        if skill is None:
            raise TypeCheckError(f"unknown skill {expr.op}")
        names = [name for name, _ in skill.program.params]
        return evaluate(skill.program.body, dict(zip(names, values, strict=True)), skills, meter, limits, skill_depth + 1)
    spec = OPS[expr.op]
    result = spec.fn(expr.param, *values)
    if isinstance(result, tuple) and len(result) > MAX_LIST:
        raise EvalError("list too long")
    return result  # type: ignore[return-value]


def signatures(skills: Mapping[str, SkillLike] | None) -> dict[str, tuple[tuple[str, ...], str]]:
    """Signature of every skill, resolving skills that call other skills (order independent, cycles rejected)."""
    pending = dict(skills or {})
    result: dict[str, tuple[tuple[str, ...], str]] = {}
    while pending:
        progressed = False
        for name in sorted(pending):
            program = pending[name].program
            try:
                kind = infer(program.body, dict(program.params), result)
            except TypeCheckError:
                continue
            result[name] = (tuple(t for _, t in program.params), kind)
            del pending[name]
            progressed = True
        if not progressed:
            raise TypeCheckError("skills reference an unknown skill or form a cycle: " + ", ".join(sorted(pending)))
    return result


def run(program: Program, inputs: Mapping[str, Any], *, skills: Mapping[str, SkillLike] | None = None,
        limits: ExecLimits = ExecLimits(), meter: Meter | None = None) -> int | list[int]:
    """Type-check and run ``program``. Raises a ``DslError`` subclass on any violation."""
    check_limits(program, limits)
    env_types = dict(program.params)
    infer(program.body, env_types, signatures(skills))
    if set(inputs) != set(env_types):
        raise TypeCheckError("inputs do not match the program parameters")
    env = {}
    for name, kind in program.params:
        raw = inputs[name]
        # the length is checked before the list is walked and copied (audit 2026-12-18, AL-01)
        if isinstance(raw, (list, tuple)) and len(raw) > min(limits.max_input_len, MAX_LIST):
            raise ResourceError("input too long")
        env[name] = _freeze(raw, kind)
    meter = meter or Meter(limits.max_steps)
    return thaw(evaluate(program.body, env, skills, meter, limits))


def run_text(text: str, x: list[int], **kwargs: Any) -> int | list[int]:
    return run(Program.parse(text), {"x": x}, **kwargs)
