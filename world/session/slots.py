"""A slot: one decision of the agent written as a small formula that is read and computed, never executed (step 05.1).

A formula uses add, sub, mul, div, mod, if, whole numbers and the named inputs of its slot. Fractions are passed in
thousandths. ``if`` takes its second part when the first is above zero, as in the language of the solutions.
"""

from __future__ import annotations

from collections.abc import Mapping

from world.language.reader import Program, read_with

INPUTS = {  # docs/UNITED_AGENT_ARCHITECTURE.md in ecooorg/Aether, section 8
    "goal_value": ("forecast", "progress", "attempts", "boredom", "tension"),
    "step_price": ("habit", "size", "closeness"),
    "ask_value": ("rivals", "questions", "doubt"),
    "keep_piece": ("uses", "saved", "age"),
    "share": ("boredom", "tension", "curiosity", "energy"),  # one formula for each part of the budget
}
ARITY = {"add": 2, "sub": 2, "mul": 2, "div": 2, "mod": 2, "if": 3}
MOST_NODES = 60
LARGEST = 2**62


class NotASlot(ValueError):
    """The text is not a formula for this slot."""


def formula(slot: str, text: str) -> Program:
    """The tree of the formula; raises ``NotASlot`` for anything a slot may not hold."""
    names = frozenset(INPUTS.get(slot, ()))
    if not names:
        raise NotASlot(f"there is no slot {slot}")
    try:
        tree = read_with(text, names)
    except ValueError as error:
        raise NotASlot(str(error)) from None
    waiting, nodes = [tree], 0
    while waiting:
        part = waiting.pop()
        nodes += 1
        if nodes > MOST_NODES:
            raise NotASlot("too long")
        if isinstance(part, tuple):
            if ARITY.get(part[0]) != len(part) - 1:
                raise NotASlot(f"a slot has no {part[0]}")
            waiting.extend(part[1:])
    return tree


def value(tree: Program, inputs: Mapping[str, int]) -> int | None:
    """The number the formula gives; None when it divides by zero or grows too large."""
    if isinstance(tree, int):
        return tree if abs(tree) <= LARGEST else None
    if isinstance(tree, str):
        return inputs[tree]
    if tree[0] == "if":
        first = value(tree[1], inputs)
        return None if first is None else value(tree[2 if first > 0 else 3], inputs)
    x, y = value(tree[1], inputs), value(tree[2], inputs)
    if x is None or y is None or (y == 0 and tree[0] in ("div", "mod")):
        return None
    made = {"add": x.__add__, "sub": x.__sub__, "mul": x.__mul__, "div": x.__floordiv__, "mod": x.__mod__}[tree[0]](y)
    return made if abs(made) <= LARGEST else None
