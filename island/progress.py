"""The entry of one agent for the Owner's page (Aether `control-center/goals.json`, list `history`).

    python -m island.progress --learner ideas.a+b lives.json [...]

For each goal, the islands that hold it out of those that measure it, counted as the replacement rule counts them
(`generation.table`), and the mean share of the last day's exam in the plain lives.
"""

import argparse
import json
from pathlib import Path

from .generation import table


def entry(lives: list[dict], learner: str) -> dict:
    """{"exam": mean share, "islands": {goal number: [[held, measured], ...]}}; the first goal has two halves."""
    plain = [r for r in lives if r.get("learner") == learner and "failed" not in r and r["arm"] == "learner"
             and not r.get("change")]
    if not plain:
        raise ValueError(f"no plain life of {learner}")
    islands: dict = {}
    for mark, held in table(lives, learner).items():
        islands.setdefault(mark.split()[0], []).append([sum(held.values()), len(held)])
    exam = sum(r["exams"][max(r["exams"], key=int)]["all"] for r in plain) / len(plain)
    return {"exam": round(exam, 3), "islands": dict(sorted(islands.items()))}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--learner", required=True)
    parser.add_argument("lives", nargs="+")
    args = parser.parse_args()
    lives = [life for path in args.lives for life in json.loads(Path(path).read_text(encoding="utf-8"))]
    print(json.dumps(entry(lives, args.learner)))


if __name__ == "__main__":
    main()
