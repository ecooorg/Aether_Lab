"""Bottom-up enumerative synthesis with observational-equivalence pruning.

Expressions are enumerated by size; two expressions that give the same outputs on every example are
interchangeable, so only the first (smallest) is kept. Verified library skills are extra unary operations.
The search is deterministic and bounded by a candidate budget; it returns the smallest matching expression.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from ace.core.limits import Budget, LimitReached

from .dsl import INT, LIST, OP_ORDER, OPS, Call, DslError, Expr, Var
from .dsl.interpreter import Meter, SkillLike, evaluate, signatures
from .dsl.nodes import size as expr_size
from .dsl.ops import param_values

# 0.33.7: the library grew to 2618 skills in the 48-hour trial and every one was an extra unary operation, which
# multiplied the enumeration and lowered the solve rate at fixed depth. Skills that behave alike on the probe lists,
# or like a built-in unary operation, add nothing; of the rest only the smallest MAX_LIBRARY_OPS are searched.
MAX_LIBRARY_OPS = 200
PROBES: tuple[tuple[int, ...], ...] = ((), (0,), (1,), (3, 1, 2), (5, 5, 1), (2, -1, 4, 0), (7, 3, 3, 9, 1), (-2, 6, 6, -2, 0, 8),
                                       (1, 2, 3, 4, 5, 6), (9, 0, 9, 0, 4, 4, 1, 2))
PARAM_CANDIDATES = {"nat": (0, 1, 2, 3), "int": (0, 1, 2, -1), "pos": (2, 3)}
Example = tuple[Sequence[int], int | Sequence[int]]


@dataclass
class SynthResult:
    expr: Expr | None
    status: str  # found | exhausted | budget
    size: int = 0
    candidates: int = 0


def _freeze(value: int | Sequence[int]) -> int | tuple[int, ...]:
    return value if isinstance(value, int) else tuple(value)


def _behaviour(body: Expr, skills: Mapping[str, SkillLike]) -> tuple:
    out: list[object] = []
    for probe in PROBES:
        value: object
        try:
            value = evaluate(body, {"x": probe}, skills, Meter(5_000), _LIMITS)
        except (DslError, KeyError):
            value = "error"
        out.append(value)
    return tuple(out)


def select_library(skills: Mapping[str, SkillLike], candidates: Sequence[str], cap: int | None = None) -> list[str]:
    """Skill ids worth searching: one per distinct behaviour, none equal to a built-in list operation, smallest first.

    ``cap`` defaults to the module's MAX_LIBRARY_OPS read at call time, so an experiment can vary it (library A/B)."""
    cap = MAX_LIBRARY_OPS if cap is None else cap
    known = {_behaviour(Call(name, None, (Var("x"),)), {}) for name in OP_ORDER
             if len(OPS[name].arg_types) == 1 and OPS[name].param is None and OPS[name].arg_types[0] == LIST}
    chosen: list[str] = []
    for skill_id in sorted(candidates, key=lambda k: (expr_size(skills[k].program.body), k)):
        if len(chosen) >= cap:
            break
        key = _behaviour(skills[skill_id].program.body, skills)
        if key in known:
            continue
        known.add(key)
        chosen.append(skill_id)
    return sorted(chosen)


def _unary_variants(skills: Mapping[str, SkillLike] | None) -> list[tuple[str, int | None, str, str]]:
    """(op, param, arg type, result type) for every single-argument operation, in a fixed order."""
    variants: list[tuple[str, int | None, str, str]] = []
    for name in OP_ORDER:
        spec = OPS[name]
        if len(spec.arg_types) != 1:
            continue
        if spec.param is None:
            variants.append((name, None, spec.arg_types[0], spec.result))
        else:
            for value in param_values(spec.param, PARAM_CANDIDATES[spec.param]):
                variants.append((name, value, spec.arg_types[0], spec.result))
    sigs = signatures(skills) if skills else {}
    listed = [k for k in sorted(sigs) if sigs[k][0] == (LIST,)]
    for skill_id in select_library(skills or {}, listed) if skills else []:
        variants.append(("@" + skill_id, None, LIST, sigs[skill_id][1]))
    return variants


def synthesize(examples: Sequence[Example], *, skills: Mapping[str, SkillLike] | None = None, max_size: int = 9,
               budget: Budget | None = None, max_candidates: int = 60_000) -> SynthResult:
    if not examples:
        return SynthResult(None, "exhausted")
    inputs = [tuple(x) for x, _ in examples]
    targets = tuple(_freeze(y) for _, y in examples)
    want_type = INT if isinstance(targets[0], int) else LIST
    unary = _unary_variants(skills)
    binary = [OPS[name] for name in OP_ORDER if len(OPS[name].arg_types) == 2]
    skills_map = skills or {}
    candidates = 0
    seen: set[tuple[str, tuple]] = set()
    bank: dict[int, list[tuple[Expr, str, tuple]]] = {}

    root_vals = tuple(inputs)
    seen.add((LIST, root_vals))
    bank[1] = [(Var("x"), LIST, root_vals)]
    if want_type == LIST and root_vals == targets:
        return SynthResult(Var("x"), "found", 1, 0)

    def evaluate_call(call: Call, arg_vals: list[tuple]) -> tuple | None:
        values = []
        try:
            for index in range(len(inputs)):
                env = {f"a{i}": vals[index] for i, vals in enumerate(arg_vals)}
                probe = Call(call.op, call.param, tuple(Var(f"a{i}") for i in range(len(arg_vals))))
                values.append(evaluate(probe, env, skills_map, Meter(5_000), _LIMITS))
        except (DslError, KeyError):
            return None
        return tuple(values)

    for level in range(2, max_size + 1):
        bank[level] = []
        proposals: list[tuple[Call, str, list[tuple]]] = []
        for spec in binary:
            for left_size in range(1, level - 1):
                right_size = level - 1 - left_size
                for left, lkind, lvals in bank.get(left_size, []):
                    if lkind != spec.arg_types[0]:
                        continue
                    for right, rkind, rvals in bank.get(right_size, []):
                        if rkind == spec.arg_types[1]:
                            proposals.append((Call(spec.name, None, (left, right)), lkind, [lvals, rvals]))
        for op, param, arg_type, _result in unary:
            for expr, kind, vals in bank.get(level - 1, []):
                if kind == arg_type:
                    proposals.append((Call(op, param, (expr,)), kind, [vals]))
        for call, _kind, arg_vals in proposals:
            candidates += 1
            if budget is not None:
                try:
                    budget.spend_candidates()
                    if candidates % 256 == 0:
                        budget.check_time()
                except LimitReached:
                    return SynthResult(None, "budget", level, candidates)
            if candidates > max_candidates:
                return SynthResult(None, "budget", level, candidates)
            maybe = evaluate_call(call, arg_vals)
            if maybe is None:
                continue
            vals = maybe
            result_type = INT if isinstance(vals[0], int) else LIST
            key = (result_type, vals)
            if key in seen:
                continue
            seen.add(key)
            bank[level].append((call, result_type, vals))
            if result_type == want_type and vals == targets:
                return SynthResult(call, "found", level, candidates)
    return SynthResult(None, "exhausted", max_size, candidates)


from .dsl.interpreter import ExecLimits  # noqa: E402

_LIMITS = ExecLimits()
