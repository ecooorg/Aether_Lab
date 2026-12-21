"""Structural identity of a candidate: the same program with other variable names or other formatting is the same
candidate. Novelty is decided on this digest, so renaming a variable or reformatting earns nothing.

Canonical form: the source is parsed, docstrings are dropped, every parameter and local name of the function is
renamed in order of first appearance (v0, v1, ...), builtins and the function name are kept, and the tree is unparsed.
"""

from __future__ import annotations

import ast
import builtins
import hashlib

BUILTIN_NAMES = frozenset(dir(builtins))


class _Rename(ast.NodeTransformer):
    def __init__(self, keep: set[str]) -> None:
        self.keep = keep
        self.names: dict[str, str] = {}

    def _name(self, name: str) -> str:
        if name in self.keep:
            return name
        return self.names.setdefault(name, f"v{len(self.names)}")

    def visit_arg(self, node: ast.arg) -> ast.arg:
        node.arg = self._name(node.arg)
        node.annotation = None
        return node

    def visit_Name(self, node: ast.Name) -> ast.Name:
        node.id = self._name(node.id)
        return node


def canonical(source: str) -> str:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return source
    keep = set(BUILTIN_NAMES)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            keep.add(node.name)
            node.returns = None
            body = node.body
            if (
                body
                and isinstance(body[0], ast.Expr)
                and isinstance(body[0].value, ast.Constant)
                and isinstance(body[0].value.value, str)
            ):
                node.body = body[1:] or [ast.Pass()]
    tree.body = [
        n
        for n in tree.body
        if not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str))
    ]
    tree = _Rename(keep).visit(tree)
    return ast.unparse(ast.fix_missing_locations(tree))


def structure_digest(source: str) -> str:
    return hashlib.sha256(canonical(source).encode("utf-8")).hexdigest()
