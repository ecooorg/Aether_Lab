"""The project day by day, for the Owner's page: what the agent holds on the same islands every day, and the work done.

    python -m island.days plan                                   # what the daily lives are told
    python -m island.days work --run ID --day D lives.json       # the work of one finished series
    python -m island.days result --day D [--learner L] lives.json
    python -m island.days day                                    # today in Zurich

The islands `SEEDS` are lived on every day by the agent of that day, so a changed number means a changed agent or
island, not other islands. They are shown, never used to choose a successor or to train anything. `days.json` holds
counts only and is public; the lives themselves stay in the private store.
"""

from __future__ import annotations

import argparse
import datetime
import json
from pathlib import Path
from statistics import median
from zoneinfo import ZoneInfo

from . import series
from .control import SEEDS
from .progress import entry

ROOT = Path(__file__).resolve().parent
PATH = ROOT / "days.json"
PASSPORT = ROOT.parent / "agent" / "passport.json"
ARMS = ("forgetful.none,learner.none,random.none,learner.rule,unkept.harm,learner.harm,learner.body,rote.none,"
        "aimless.none")


def base() -> str:
    return json.loads(PASSPORT.read_text(encoding="utf-8"))["learner"]


def plan(learner: str) -> str:
    return f"--learners {learner} --lives {ARMS} --seeds {SEEDS}"


def today(now: datetime.datetime | None = None) -> str:
    return (now or datetime.datetime.now(datetime.UTC)).astimezone(ZoneInfo("Europe/Zurich")).date().isoformat()


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"seeds": SEEDS, "days": {}}


def result(book: dict, day: str, lives: list[dict], learner: str) -> None:
    """The day's measurement of the agent; a later one of the same day takes its place."""
    plain = [r for r in lives if r.get("learner") == learner and r.get("arm") == "learner" and not r.get("change")
             and "failed" not in r]
    seconds = [r["seconds"] for r in plain if "seconds" in r]
    made = {"agent": learner, **entry(lives, learner)}
    if seconds:
        made["seconds"] = round(median(seconds), 1)
    book["days"].setdefault(day, {})["result"] = made


def work(book: dict, day: str, run: str, lives: list[dict], agent: str) -> None:
    """One finished series: how much was lived and which others than the agent were judged. Counted once."""
    if any(run in d.get("work", {}).get("runs", []) for d in book["days"].values()):
        return
    done = book["days"].setdefault(day, {}).setdefault("work", {"runs": [], "lives": 0, "candidates": []})
    good = [r for r in lives if "failed" not in r]
    done["runs"].append(run)
    done["lives"] += len(good)
    done["candidates"] = sorted({*done["candidates"], *(r["learner"] for r in good if r.get("learner"))} - {agent})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("what", choices=("plan", "work", "result", "day"))
    parser.add_argument("lives", nargs="*")
    parser.add_argument("--day")
    parser.add_argument("--run")
    parser.add_argument("--learner")
    parser.add_argument("--path", type=Path, default=PATH)
    args = parser.parse_args()
    if args.what == "plan":
        print(plan(args.learner or base()))
        return
    if args.what == "day":
        print(today())
        return
    book = load(args.path)
    lives = [life for path in args.lives for life in series.read(path)]
    day = args.day or today()
    if args.what == "work":
        work(book, day, args.run, lives, args.learner or base())
    else:
        result(book, day, lives, args.learner or base())
    book["days"] = dict(sorted(book["days"].items()))
    args.path.write_text(json.dumps(book, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
