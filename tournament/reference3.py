"""A second interpreter of language 3, written separately in plain Python and slow on purpose. Both must agree."""

from __future__ import annotations

from .lists import ARITY  # those of language 3 and the two for lists


class Stop(Exception):
    pass


def tree(text: str):
    stack: list = []
    for letter in text:
        k = ARITY[letter]
        parts = stack[len(stack) - k :]
        del stack[len(stack) - k :]
        stack.append((letter, *parts))
    (made,) = stack
    return made


def value(t, x: int, y: int, fuel: list[int]) -> int:
    fuel[0] -= 1
    if fuel[0] < 0:
        raise Stop
    name = t[0]
    if name in "ABCKL":
        return {"A": 0, "B": 1, "C": 2, "K": x, "L": y}[name]
    if name == "I":
        return value(t[2] if value(t[1], x, y, fuel) <= 0 else t[3], x, y, fuel)
    if name == "J":
        times, state = value(t[2], x, y, fuel), value(t[3], x, y, fuel)
        k = 1
        while k <= times:
            state, k = value(t[1], state, k, fuel), k + 1
        return state
    if name == "N":
        times, u, v = (value(p, x, y, fuel) for p in t[3:])
        while times > 0:
            u, v = value(t[1], u, v, fuel), value(t[2], u, v, fuel)
            times -= 1
        return u
    if name == "M":
        left, m = value(t[2], x, y, fuel), 0
        if left < 0:
            raise Stop
        while True:
            if value(t[1], m, 0, fuel) <= 0:
                if left == 0:
                    return m
                left -= 1
            m += 1
    a, b = value(t[1], x, y, fuel), value(t[2], x, y, fuel)
    if name in "GH" and b == 0:
        raise Stop
    made = {"D": lambda: a + b, "E": lambda: a - b, "F": lambda: a * b, "G": lambda: a // b, "H": lambda: a % b}[name]()
    if abs(made) > 2**61:
        raise Stop
    return made


def values(text: str, count: int, per_term: int) -> list[int | None]:
    out: list[int | None] = []
    for n in range(count):
        try:
            out.append(value(tree(text), n, 0, [per_term]))
        except Stop:
            out.append(None)
    return out


def with_lists(t, x: tuple, y: tuple, fuel: list[int]) -> tuple:
    """The language with lists: every value is a tuple whose first place is the number."""
    fuel[0] -= 1
    if fuel[0] < 0:
        raise Stop
    name = t[0]
    if name in "ABCKL":
        return {"A": (0,), "B": (1,), "C": (2,), "K": x, "L": y}[name]
    if name == "I":
        return with_lists(t[2] if with_lists(t[1], x, y, fuel)[0] <= 0 else t[3], x, y, fuel)
    if name == "J":
        times, state = with_lists(t[2], x, y, fuel)[0], with_lists(t[3], x, y, fuel)
        for k in range(1, times + 1):
            state = with_lists(t[1], state, (k,), fuel)
        return state
    if name == "N":
        times, u, v = (with_lists(p, x, y, fuel) for p in t[3:])
        for _ in range(times[0]):
            u, v = with_lists(t[1], u, v, fuel), with_lists(t[2], u, v, fuel)
        return u
    if name == "M":
        left, m = with_lists(t[2], x, y, fuel)[0], 0
        if left < 0:
            raise Stop
        while True:
            if with_lists(t[1], (m,), (0,), fuel)[0] <= 0:
                if left == 0:
                    return (m,)
                left -= 1
            m += 1
    if name == "P":
        return with_lists(t[1], x, y, fuel)[1:] or (0,)
    a, b = with_lists(t[1], x, y, fuel), with_lists(t[2], x, y, fuel)
    if name == "O":
        return (a[0], *b)
    if name in "GH" and b[0] == 0:
        raise Stop
    p, q = a[0], b[0]
    made = {"D": lambda: p + q, "E": lambda: p - q, "F": lambda: p * q, "G": lambda: p // q, "H": lambda: p % q}[name]()
    if abs(made) > 2**61:
        raise Stop
    return (made, *a[1:])
