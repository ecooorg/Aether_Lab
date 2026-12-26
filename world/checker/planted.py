"""Planted cases: programs whose verdict is known. The checker is used only after it judged all of them correctly."""

from __future__ import annotations

import hashlib
import json
import random
from collections.abc import Iterable, Sequence
from pathlib import Path

from world.checker import Verdict, judge
from world.language import Failure, Program, engine, read, write
from world.pack.load import SHOWN, Entry

WRONG, RIGHT = 200, 200


def right_by_hand(program: Program, terms: Sequence[int]) -> int | None:
    """First wrong position, found step by step from the program's own results: a second way of judging."""
    own: list[int] = list(terms[:2])
    for place in range(len(terms)):
        value = engine.evaluate(program, place + 1, own[:place] if place > 1 else own).values[place]
        if isinstance(value, Failure) or value != terms[place]:
            return place
        if place > 1:
            own.append(value)
    return None


def collect(entries: Iterable[Entry], candidates: Iterable[tuple[str, Program]], seed: int = 1) -> list[dict]:
    """Chooses planted cases among programs that fit all shown terms."""
    known = {entry.id: entry for entry in entries}
    wrong, right = [], []
    for name, program in candidates:
        place = right_by_hand(program, known[name].terms)
        if place is not None and place < SHOWN:
            continue
        row = {"sequence": name, "program": write(program), "first_wrong": place}
        (right if place is None else wrong).append(row)
    rng = random.Random(seed)
    if len(wrong) < WRONG or len(right) < RIGHT:
        raise ValueError(f"only {len(wrong)} wrong and {len(right)} right candidates")
    return rng.sample(wrong, WRONG) + rng.sample(right, RIGHT)


def failures(cases: Iterable[dict], entries: dict[str, Entry]) -> list[str]:
    """Planted cases that the judge gets wrong; must be empty."""
    bad = []
    for case in cases:
        verdict: Verdict = judge(read(case["program"]), entries[case["sequence"]].terms)
        if (verdict.verdict == "match") != (case["first_wrong"] is None) or verdict.first_wrong != case["first_wrong"]:
            bad.append(f"{case['sequence']}: {verdict} instead of {case['first_wrong']}")
    return bad


def frozen(folder: Path, version: str = "1") -> list[dict]:
    """The stored cases of a pack, checked against their published fingerprint."""
    data = (folder / "planted.json").read_bytes()
    if hashlib.sha256(data).hexdigest() != (Path(__file__).with_name(f"planted-{version}.sha256")).read_text().strip():
        raise ValueError(f"planted.json is not the frozen set {version}")
    return json.loads(data)
