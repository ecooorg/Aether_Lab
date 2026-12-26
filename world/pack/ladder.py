"""Builds pack 3, the ladder of made tasks of rising difficulty.

    python -m world.pack.ladder --pack2 <folder of pack 2> --out <folder>

A task of rung k is a short program with k operations put on it, run by the interpreter. The same pack 2 gives the
same files, byte for byte. Contract: WORLD_SPECIFICATION.md in ecooorg/Aether, section 13. The generator belongs
to the world: no version of the agent may contain it.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from collections import Counter
from collections.abc import Iterable, Sequence
from pathlib import Path

from world.baseline import plain
from world.language import Program, engine, size
from world.language.reader import BINARY
from world.pack.build import alike, fraction, usable
from world.pack.families import family
from world.pack.load import EXTRA, SHOWN, load
from world.session.halves import View
from world.session.tools import Meter, Tools

VERSION = "3"
SEED = "aether-ladder-1"
FIRST_NUMBER = 900_000  # numbers from A900000 on are made tasks, not entries of the encyclopedia
RUNGS = (1, 2, 3, 4, 5)
# tasks of every rung in every set; five rungs together are the size of the set
SETS = {"practice": 8_000, "probe": 400, "tuning-a": 600, "tuning-b": 600, "tuning-c": 600, "final": 600}
PART = {"practice": "practice", "probe": "practice", "tuning-a": "tuning", "tuning-b": "tuning",
        "tuning-c": "tuning", "final": "final"}
BATCH = 3_000  # candidates the plain search looks at together
B0_STEPS = 1_000_000_000  # for one batch, as in an exam
DISTINCT = 5  # among the shown terms
EARLIER = (("a", 1), ("a", 2))
NOTICE = """Pack 3 of the united agent Aether: made tasks.

Every sequence was computed by a program of the world's own language; none is taken from any source.
Numbers from A900000 on are not entries of the encyclopedia.
"""


def short_programs() -> tuple[list[Program], list[Program]]:
    """Bases (up to five values) and operands (up to three, also with earlier terms)."""
    bases, operands = [], [0, 1, 2, "n", *EARLIER]
    with engine.Table(budget=40_000_000) as table:
        for entry in range(table.count):
            if table.cost(entry) > 5:
                break
            program = table.program(entry)
            bases.append(program)
            if table.cost(entry) == 3:
                operands.append(program)
    small = [0, 1, 2, "n", *EARLIER]
    operands += [(name, a, b) for name in BINARY for a in EARLIER for b in small]
    return bases, operands


def earlier(program: Program) -> int:
    """How far back the program reads its own terms: 0, 1 or 2."""
    if not isinstance(program, tuple):
        return 0
    if program[0] == "a":
        return program[1]
    return max((earlier(part) for part in program[1:]), default=0)


def make(rung: int, number: int, bases: Sequence[Program], operands: Sequence[Program]) -> Program:
    """Candidate ``number`` of a rung."""
    rng = random.Random(f"{SEED}:{rung}:{number}")
    program = rng.choice(bases)
    for _ in range(rung):
        name = rng.choice((*BINARY, *BINARY, "sum", "prod"))
        if name in ("sum", "prod"):
            program = (name, program)
        else:
            other = rng.choice(operands)
            program = (name, program, other) if rng.random() < 0.5 else (name, other, program)
    back = earlier(program)
    if back == 1:
        program = ("if", "n", program, rng.choice((0, 1, 2)))
    elif back == 2:
        program = ("if", ("sub", "n", 1), program, ("if", "n", rng.choice((0, 1, 2)), rng.choice((0, 1, 2))))
    return program


def terms_of(program: Program) -> list[int] | None:
    """The terms of a task, cut as those of the encyclopedia are; None when it is no task."""
    if size(program) > 60:
        return None
    values: list[int] = []
    for value in engine.evaluate(program, 40).values:
        if not isinstance(value, int):
            break
        values.append(value)
    kept = usable(values, set())
    return kept if kept and len(set(kept[:SHOWN])) >= DISTINCT else None


def solved_by_plain_search(tasks: Sequence[Sequence[int]]) -> set[int]:
    """Numbers of the tasks for which B0 finds a program that fits every term."""
    views = [View(str(k), "f01", tuple(terms[:SHOWN])) for k, terms in enumerate(tasks)]
    tools = Tools(Meter(B0_STEPS), "solver", B0_STEPS)
    fits, _ = plain.search(views, tools)
    solved = set()
    for name, found in fits.items():
        terms = tuple(tasks[int(name)])
        if found and engine.evaluate(found[0].program, len(terms), terms).values == terms:
            solved.add(int(name))
    return solved


def stretches(rows: Iterable[Sequence[int]]) -> set[tuple[int, ...]]:
    return {stretch for terms in rows for stretch in alike(terms)}


def tasks_of(rung: int, count: int, taken: set[tuple[int, ...]]) -> list[list[int]]:
    """The first ``count`` candidates that are tasks, unlike all taken before and, above rung 1, beyond B0."""
    bases, operands = short_programs()
    found: list[list[int]] = []
    number = 0
    while len(found) < count:
        batch: list[list[int]] = []
        while len(batch) < BATCH:
            terms = terms_of(make(rung, number, bases, operands))
            number += 1
            if number > 400 * count + 100_000:
                raise ValueError(f"rung {rung} cannot be filled")
            if terms is not None and not any(s in taken for s in alike(terms)):
                taken.update(alike(terms))
                batch.append(terms)
        easy = solved_by_plain_search(batch) if rung > 1 else set()
        found += [terms for k, terms in enumerate(batch) if k not in easy]
    return found[:count]


def build(table: dict, taken: set[tuple[int, ...]], sets: dict[str, int] | None = None) -> dict[str, bytes]:
    """``table`` is the family table of the encyclopedia packs, ``taken`` the stretches no task may repeat."""
    sets = sets or SETS
    total = sum(sets.values())
    rows: list[dict] = []
    for rung in RUNGS:
        tasks = tasks_of(rung, total, taken)
        tasks.sort(key=lambda terms: fraction(SEED, "set", *terms))
        start = 0
        for use, count in sets.items():
            rows += [{"use": use, "rung": rung, "terms": terms} for terms in tasks[start : start + count]]
            start += count
    rows.sort(key=lambda row: fraction(SEED, "number", *row["terms"]))
    lines: dict[str, list[str]] = {"practice": [], "tuning": [], "final": []}
    uses: Counter[str] = Counter()
    families: dict[str, Counter[str]] = {part: Counter() for part in lines}
    for number, row in enumerate(rows):
        part, kind = PART[row["use"]], family(row["terms"][:SHOWN], table)
        entry = {"id": f"A{FIRST_NUMBER + number:06d}", "use": row["use"], "family": kind, "rung": row["rung"],
                 "terms": row["terms"]}
        lines[part].append(json.dumps(entry, separators=(",", ":")))
        uses[row["use"]] += 1
        families[part][kind] += 1
    files = {f"{part}.jsonl": ("\n".join(one) + "\n").encode() for part, one in lines.items()}
    files["NOTICE.txt"] = NOTICE.encode()
    manifest = {
        "schema": "world-pack@1",
        "pack": VERSION,
        "seed": SEED,
        "rules": {"shown": SHOWN, "extra": EXTRA, "rungs": list(RUNGS), "distinct": DISTINCT},
        "counts": {part: len(one) for part, one in lines.items()},
        "uses": dict(sorted(uses.items())),
        "families": {part: dict(sorted(one.items())) for part, one in families.items()},
        "family_table": table,
        "files": {name: {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
                  for name, data in sorted(files.items())},
    }
    files["manifest.json"] = (json.dumps(manifest, indent=1, sort_keys=True) + "\n").encode()
    return files


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--pack2", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    old = [entry for part in ("practice", "tuning", "final") for entry in load(args.pack2, part, "2").values()]
    table = json.loads((args.pack2 / "manifest.json").read_text(encoding="utf-8"))["family_table"]
    files = build(table, stretches(entry.terms for entry in old))
    args.out.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (args.out / name).write_bytes(data)
    print(json.dumps({name: hashlib.sha256(data).hexdigest() for name, data in sorted(files.items())}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
