"""The quick test, before any long series: a few short lives of several learners, set beside the first of them.

    python -m island.quick lives.json.gz [lives.json.gz ...]

reads series of `trial.py` (such as `--days 2 --seeds 71001-71080`, minutes on the machines) and tells for each day the
share of solved tasks, the mean order of the forecasts (`bench.ranking_score`) and on how many islands the mark of
foretelling is held, with the difference to the first learner on the same islands and its usual error. What the week
shows is mostly there on day 1 to 3: in generation 10 the theorist foretold itself worse from the first day on.

It decides nothing. Islands used here are for development only and never again for a choice (`generation.py`).
"""

import gzip
import json
import statistics
import sys
from pathlib import Path


def read(paths: list) -> dict:
    """learner -> island -> exams, of the usual lives on the first island."""
    out: dict = {}
    for path in paths:
        raw = Path(path).read_bytes()
        for life in json.loads(gzip.decompress(raw) if str(path).endswith(".gz") else raw):
            usual = life["arm"] == "learner" and life["change"] is None and life.get("island", "near") == "near"
            if usual and "exams" in life:
                out.setdefault(life["learner"], {})[life["seed"]] = life["exams"]
    return out


def held(exam: dict) -> bool | None:
    """The mark of foretelling as the judge reads it (`judge.py`, rank)."""
    a, b = exam["ranking"], exam["ranking_by_simplicity"]
    if a is None:
        return None if exam["all"] == 1 else False
    return b is not None and a >= 0.70 and a >= b + 0.05


def beside(own: dict, base: dict, day: str, key: str) -> tuple | None:
    """(mean difference to the base, its standard error) over the islands on which both have a number."""
    pairs = [(own[seed][day][key], base[seed][day][key]) for seed in own if seed in base]
    gains = [a - b for a, b in pairs if a is not None and b is not None]
    if len(gains) < 2:
        return None
    return statistics.mean(gains), statistics.stdev(gains) / len(gains) ** 0.5


def table(lives: dict, base: str) -> str:
    shared = set.intersection(*({*name.partition(".")[2].split("+")} for name in lives))
    out = ["| Learner | Day | Islands | Solved | beside the first | Order of forecasts | beside the first | Held |",
           "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for name, islands in lives.items():
        family, _, parts = name.partition(".")
        short = "+".join([family, *(part for part in parts.split("+") if part not in shared)])
        for day in sorted({day for exams in islands.values() for day in exams}, key=int):
            exams = [exams[day] for exams in islands.values() if day in exams]
            orders = [exam["ranking"] for exam in exams if exam["ranking"] is not None]
            marks = [mark for mark in map(held, exams) if mark is not None]
            gains = ["" if name == base else told and f"{told[0]:+.3f} ± {told[1]:.3f}"
                     for told in (beside(islands, lives[base], day, key) for key in ("all", "ranking"))]
            order = f"{statistics.mean(orders):.3f}" if orders else ""
            out.append(f"| {short} | {day} | {len(exams)} | {statistics.mean(exam['all'] for exam in exams):.3f} "
                       f"| {gains[0]} | {order} | {gains[1]} | {sum(marks)} of {len(marks)} |")
    return "\n".join(out)


def main() -> None:
    lives = read(sys.argv[1:])
    first = next((name for name in lives if name.startswith("ideas.")), next(iter(lives)))
    print(table({first: lives[first], **lives}, first))


if __name__ == "__main__":
    main()
