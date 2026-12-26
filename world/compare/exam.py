"""An exam: a version of the agent solves a closed set with learning switched off. Only totals come out.

    python -m world.compare.exam --pack <folder> --set tuning-a --genesis <folder> --reverse <folder> --budget <steps>
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from world.checker import judge
from world.pack.load import Entry, load
from world.session.halves import load as load_half
from world.session.run import session

PART = {"probe": "practice", "practice": "practice", "tuning-a": "tuning", "tuning-b": "tuning", "tuning-c": "tuning",
        "final": "final"}


def entries_of(pack: Path, name: str) -> list[Entry]:
    return list(load(pack, PART[name], uses=[name]).values())


def exam(genesis: Any, reverse: Any, entries: Sequence[Entry], *, budget: int, questions: int) -> dict[str, Any]:
    """Totals of one exam. ``matched`` marks each sequence, for paired statistics inside the Lab only."""
    done = session(
        genesis, reverse, entries, number=0, budget=budget, goals=len(entries), questions=questions, exam=True)
    terms = {entry.id: entry.terms for entry in entries}
    # the closed checker does not tell which ones matched, so the exam judges once more by itself
    matched = {r.view.id: r.answer.program is not None
               and judge(r.answer.program, terms[r.view.id], genesis.pieces).verdict == "match" for r in done.results}
    if sum(matched.values()) != done.totals["matches"]:
        raise RuntimeError("two ways of counting matches disagree")
    chances = [(r.goal.forecast, matched[r.view.id]) for r in done.results]
    answers = done.totals["answers"]
    return {
        "matches": done.totals["matches"],
        "answers": answers,
        "false_share": round(1 - done.totals["matches"] / answers, 4) if answers else 0.0,
        "questions": done.totals["questions"],
        "steps": done.meter.total,
        "forecast_error": round(sum((p - y) ** 2 for p, y in chances) / len(chances), 6),
        "reference_error": round((q := sum(y for _, y in chances) / len(chances)) * (1 - q), 6),
        "matched": matched,
    }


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
