"""An exam: a version of the agent solves a closed set with learning switched off. Only totals come out.

    python -m world.compare.exam --pack <folder> --set tuning-a --genesis <folder> --reverse <folder> --budget <steps>
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
from collections.abc import Mapping, Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any

from world.checker import judge
from world.language import expand, read, write
from world.pack.load import EXTRA, SHOWN, Entry, load
from world.session.halves import load as load_half
from world.session.run import session

PART = {"probe": "practice", "practice": "practice", "tuning-a": "tuning", "tuning-b": "tuning", "tuning-c": "tuning",
        "final": "final"}


def entries_of(pack: Path, name: str) -> list[Entry]:
    return list(load(pack, PART[name], uses=[name]).values())


def skill(told: Sequence[tuple[float, bool]]) -> float | None:
    """How much better forecasts are than always naming the average; None when there is nothing to foretell."""
    share = sum(came for _, came in told) / len(told) if told else 0
    if not 0 < share < 1:
        return None
    return round(1 - sum((p - came) ** 2 for p, came in told) / len(told) / (share * (1 - share)), 4)


def sit(genesis: Any, reverse: Any, entries: Sequence[Entry], *, budget: int, questions: int) -> dict[str, Any]:
    """The agent's side of an exam: its answers and forecasts. Needs only the terms that may be told."""
    open_part = [replace(entry, terms=entry.terms[: SHOWN + EXTRA]) for entry in entries]
    done = session(
        genesis, reverse, open_part, number=0, budget=budget, goals=len(entries), questions=questions, exam=True)
    return {  # a guess is no claim
        "answers": {r.view.id: write(expand(r.answer.program, genesis.pieces))
                    if r.answer.program is not None and r.answer.sure else None for r in done.results},
        "forecasts": {r.view.id: round(r.goal.forecast, 5) for r in done.results},
        "doubt_skill": skill([(r.goal.doubt, r.answer.program is not None and not r.answer.sure)
                              for r in done.results if r.goal.doubt is not None]),
        "questions": done.totals["questions"],
        "steps": done.meter.total,
    }


def mark(sheet: Mapping[str, Any], entries: Sequence[Entry]) -> dict[str, Any]:
    """The judge's side: runs every answer on all known terms. ``matched`` stays inside the Lab."""
    if set(sheet["answers"]) != {entry.id for entry in entries}:
        raise ValueError("the sheet does not belong to this set")
    matched, answers = {}, 0
    for entry in entries:
        text = sheet["answers"][entry.id]
        answers += text is not None
        matched[entry.id] = text is not None and judge(read(text), entry.terms).verdict == "match"
    right = sum(matched.values())
    errors = [(sheet["forecasts"][name] - got) ** 2 for name, got in matched.items()]
    share = right / len(entries)
    return {
        "matches": right,
        "answers": answers,
        "false_share": round(1 - right / answers, 4) if answers else 0.0,
        "questions": sheet["questions"],
        "steps": sheet["steps"],
        "doubt_skill": sheet.get("doubt_skill"),
        "forecast_error": round(sum(errors) / len(errors), 6),
        "reference_error": round(share * (1 - share), 6),
        "matched": matched,
    }


def exam(genesis: Any, reverse: Any, entries: Sequence[Entry], *, budget: int, questions: int) -> dict[str, Any]:
    return mark(sit(genesis, reverse, entries, budget=budget, questions=questions), entries)


def spread(marks: Mapping[str, bool], draws: int = 2000, seed: int = 1) -> float:
    """Standard error of the number of matches if other sequences of the same kind had been drawn."""
    rng, values = random.Random(seed), [int(v) for v in marks.values()]
    return round(statistics.pstdev(sum(rng.choices(values, k=len(values))) for _ in range(draws)), 2)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for name in ("pack", "genesis", "reverse"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--set", choices=sorted(PART), required=True)
    parser.add_argument("--budget", type=int, required=True)
    parser.add_argument("--questions", type=int, default=10**6)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--empty", action="store_true", help="start from empty memory")
    args = parser.parse_args()
    halves = [load_half(half, folder, None if args.empty else folder / "memory", args.seed)
              for half, folder in (("genesis", args.genesis), ("reverse", args.reverse))]
    outcome = exam(*halves, entries_of(args.pack, args.set), budget=args.budget, questions=args.questions)
    outcome["sampling_error"] = spread(outcome.pop("matched"))
    print(json.dumps({"set": args.set, "seed": args.seed, "budget": args.budget, **outcome}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
