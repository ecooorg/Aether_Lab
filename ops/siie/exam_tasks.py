"""Hidden exam material, drawn anew for every run from a seed that did not exist before the run.

Four kinds of task: list problems from the Lab's families with new parameters, list problems composed at random
from a small grammar, populations for parent selection, and simulated Lab worlds for task choice. Nothing here
runs candidate code and no candidate ever sees a reference or an outcome before it has answered.
"""

from __future__ import annotations

import hashlib
import hmac
import random
import sys
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "ops" / "arena")]
import anchor  # noqa: E402

from polygon import curriculum, export, generated, tasks, varied  # noqa: E402

HIDDEN_INPUTS = 60
EXAMPLES = 4


def rng_for(seed: bytes, *parts: object) -> random.Random:
    digest = hmac.new(seed, "|".join(map(str, parts)).encode(), hashlib.sha256).digest()
    return random.Random(int.from_bytes(digest[:8], "big"))


# ---------------------------------------------------------------- list problems


def _family_task(rng: random.Random) -> tuple[str, Callable[[list[int]], object], Callable]:
    groups = (curriculum.FAMILIES[:14], varied.FAMILIES, generated.families(len(generated.catalogue())))
    _, describe, _, make, params, inputs = rng.choice(rng.choice(groups))
    param = rng.randint(min(params), max(params) + 3)
    return describe(param), make(param), inputs(param, rng.randint(0, 2))


KEEP = (
    ("keep the values greater than {c}", lambda v, c: [x for x in v if x > c]),
    ("keep the values smaller than {c}", lambda v, c: [x for x in v if x < c]),
    ("keep the values divisible by {m}", lambda v, c, m=0: [x for x in v if x % m == 0]),
    ("keep the values not divisible by {m}", lambda v, c, m=0: [x for x in v if x % m != 0]),
    ("keep the values at even indices (0, 2, 4, ...)", lambda v, c: v[::2]),
    ("drop every value equal to the one just before it", lambda v, c: [
        x for i, x in enumerate(v) if i == 0 or v[i - 1] != x]),
    ("keep all values", lambda v, c: list(v)),
)
CHANGE = (
    ("replace each value by its absolute value", lambda v, m: [abs(x) for x in v]),
    ("replace each value by its remainder modulo {m} (Python %)", lambda v, m: [x % m for x in v]),
    ("replace the list by the differences between neighbours (next minus previous)", lambda v, m: [
        b - a for a, b in zip(v, v[1:], strict=False)]),
    ("replace each value by the sum of the values up to and including it", lambda v, m: [
        sum(v[: i + 1]) for i in range(len(v))]),
    ("replace each value by the largest value up to and including it", lambda v, m: [
        max(v[: i + 1]) for i in range(len(v))]),
    ("change nothing", lambda v, m: list(v)),
)
REDUCE = (
    ("The sum.", sum),
    ("The number of different values.", lambda v: len(set(v))),
    ("The largest value; 0 if nothing is left.", lambda v: max(v, default=0)),
    ("The smallest value; 0 if nothing is left.", lambda v: min(v, default=0)),
    ("Largest minus smallest value; 0 if nothing is left.", lambda v: max(v) - min(v) if v else 0),
    ("The last value; 0 if nothing is left.", lambda v: v[-1] if v else 0),
    ("The number of values greater than the one just before them.", lambda v: sum(
        b > a for a, b in zip(v, v[1:], strict=False))),
    ("The length of the longest run of equal neighbouring values.", lambda v: max(
        (n for n in range(1, len(v) + 1) for i in range(len(v) - n + 1) if len(set(v[i : i + n])) == 1), default=0)),
)


def _composed_task(rng: random.Random) -> tuple[str, Callable[[list[int]], object], Callable]:
    c, m, k = rng.randint(-4, 6), rng.randint(2, 7), rng.randint(2, 7)
    (first, keep), (second, change), (third, reduce) = rng.choice(KEEP), rng.choice(CHANGE), rng.choice(REDUCE)
    kept = (lambda v: keep(v, c, m)) if "{m}" in first else (lambda v: keep(v, c))
    text = f"First {first.format(c=c, m=m)}, then {second.format(m=k)}. {third}"
    longest = rng.choice((8, 12, 16))
    return text, lambda v: reduce(change(kept(v), k)), lambda r: [
        r.randint(-9, 12) for _ in range(r.randint(0, longest))]


def solve_task(seed: bytes, stream: str, kind: str, index: int) -> dict:
    """One list problem: the public part a twin sees, and the hidden inputs with the right answers."""
    draw = {"families": _family_task, "composed": _composed_task}[kind]
    for attempt in range(100):
        rng = rng_for(seed, "solve", stream, kind, index, attempt)
        text, reference, inputs = draw(rng)
        shown = [[3, 1, 2]] + [inputs(rng) for _ in range(EXAMPLES - 1)]
        hidden = [[], [0]] + [inputs(rng) for _ in range(HIDDEN_INPUTS)]
        answers = [reference(list(v)) for v in hidden]
        common = max(answers.count(a) for a in answers)
        if common <= 0.7 * len(answers) and len({reference(list(v)) for v in shown}) > 1:
            break
    name = f"exam_{kind}_{index:03d}"
    task = tasks.Task(name, text, name, "int", reference, tasks.SOLVE_POLICY, kind="solve", inputs=inputs)
    public = {
        "description": text, "function": name, "output": "int", "digest": f"exam-{index}",
        "baseline": task.baseline_source(), "calls": sorted(task.policy.calls), "no_regression_sets": [],
        "properties": [], "policy": export.policy(task), **export._solve_fields(task),
        "examples": [{"input": v, "output": reference(list(v))} for v in shown],
    }
    return {"task": task, "public": public, "inputs": hidden, "answers": answers}


# ---------------------------------------------------------------- the older single-mechanism tasks, never repeated


def populations(seed: bytes, stream: str, count: int) -> list[dict]:
    return anchor.genesis_tasks(seed, f"exam-{stream}", 0, count)


def archives(seed: bytes, stream: str, count: int) -> list[dict]:
    return anchor.reverse_tasks(seed, f"exam-{stream}", 0, count)


# ---------------------------------------------------------------- a simulated Lab for task choice


class World:
    """Tasks with hidden chances. A verdict arrives one batch late, as in the real Lab; a second accepted answer to
    a solved task is rarely new. ``pick`` returns what the choice was worth: 1 for an accepted, new answer."""

    BATCHES, BATCH = 10, 6

    def __init__(self, seed: bytes, stream: str, index: int):
        rng = rng_for(seed, "world", stream, index)
        self.rng = rng
        self.tasks: dict[str, dict] = {}
        self.chance: dict[str, float] = {}
        for family in range(rng.randint(8, 12)):
            ease = rng.betavariate(1.2, 1.6)
            for level in range(rng.randint(2, 4)):
                name = f"fam{family}_l{level}"
                self.chance[name] = min(0.97, max(0.02, ease - 0.12 * level + rng.uniform(-0.1, 0.1)))
                self.tasks[name] = {
                    "kind": "solve", "description": f"Family {family}, level {level}.", "function": name,
                    "output": "int", "digest": name, "calls": [], "methods": [], "names": [], "examples": [],
                }
        self.accepted = dict.fromkeys(self.tasks, 0)

    def judge(self, task_id: str) -> tuple[bool, bool]:
        """(accepted, novel). Draws a fixed number of random values, so both trees meet the same luck per step."""
        first, second = self.rng.random(), self.rng.random()
        accepted = first < self.chance[task_id]
        novel = accepted and second < 0.95 * 0.15 ** min(3, self.accepted[task_id])
        self.accepted[task_id] += accepted
        return accepted, novel
