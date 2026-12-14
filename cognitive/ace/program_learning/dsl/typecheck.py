"""Static typing of DSL expressions (including calls to library skills)."""

from __future__ import annotations

from collections.abc import Mapping

from .nodes import Const, Expr, Var
from .ops import INT, OPS, TypeCheckError, param_ok

Signature = tuple[tuple[str, ...], str]


def infer(expr: Expr, env: Mapping[str, str], skills: Mapping[str, Signature] | None = None) -> str:
    if isinstance(expr, Var):
        if expr.name not in env:
            raise TypeCheckError(f"unbound variable {expr.name}")
        return env[expr.name]
    if isinstance(expr, Const):
        return INT
    if expr.op.startswith("@"):
        signature = (skills or {}).get(expr.op[1:])
        if signature is None:
            raise TypeCheckError(f"unknown skill {expr.op}")
        arg_types, result = signature
        if expr.param is not None:
            raise TypeCheckError("a skill call takes no parameter")
    else:
        spec = OPS.get(expr.op)
        if spec is None:
            raise TypeCheckError(f"unknown operation {expr.op}")
        if not param_ok(spec.param, expr.param):
            raise TypeCheckError(f"bad parameter for {expr.op}")
        arg_types, result = spec.arg_types, spec.result
    if len(expr.args) != len(arg_types):
        raise TypeCheckError(f"{expr.op} expects {len(arg_types)} argument(s)")
    for argument, wanted in zip(expr.args, arg_types, strict=True):
        got = infer(argument, env, skills)
        if got != wanted:
            raise TypeCheckError(f"{expr.op} expects {wanted}, got {got}")
    return result
