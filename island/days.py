"""The project day by day, for the Owner's page: what the agent holds on the same islands every day, and the work done.

    python -m island.days plan                                   # what the daily lives are told
    python -m island.days work --run ID --day D lives.json       # the work of one finished series
    python -m island.days screen --day D --label gen5 lives.json [...]   # all series of one generation so far
    python -m island.days result --day D [--learner L] [--before F --was L] lives.json
    python -m island.days day                                    # today in Zurich

The islands `SEEDS` are lived on every day by the agent of that day, so a changed number means a changed agent or
island, not other islands. They are shown, never used to choose a successor or to train anything. `days.json` holds
counts only and is public; the lives themselves stay in the private store.

`focus` in that file is what to work on now, made from the counts at every write and by nobody's judgement: the goals
not reached, the largest gap first; what the best earlier day had; and what the best changed copy did for each goal.
"""

from __future__ import annotations

import argparse
import datetime
import json
import math
from pathlib import Path
from statistics import median
from zoneinfo import ZoneInfo

from . import series
from .control import SEEDS
from .generation import COUNTED, NEEDED, compared, lived, table, verdict
from .progress import entry

ROOT = Path(__file__).resolve().parent
PATH = ROOT / "days.json"
PASSPORT = ROOT.parent / "agent" / "passport.json"
ARMS = ("forgetful.none,learner.none,random.none,learner.rule,unkept.harm,learner.harm,learner.body,rote.none,"
        "aimless.none,far.learner.none,far.forgetful.none,far.aimless.none")


def base() -> str:
    return json.loads(PASSPORT.read_text(encoding="utf-8"))["learner"]


def plan(learner: str) -> str:
    return f"--learners {learner} --lives {ARMS} --seeds {SEEDS}"


def today(now: datetime.datetime | None = None) -> str:
    return (now or datetime.datetime.now(datetime.UTC)).astimezone(ZoneInfo("Europe/Zurich")).date().isoformat()


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"seeds": SEEDS, "days": {}}


def result(book: dict, day: str, lives: list[dict], learner: str, before: tuple | None = None) -> None:
    """The day's measurement of the agent; a later one of the same day takes its place."""
    plain = [r for r in lived(lives, learner) if r.get("arm") == "learner" and not r.get("change")]
    seconds = [r["seconds"] for r in plain if "seconds" in r]
    made = {"agent": learner, **entry(lives, learner)}
    if seconds:
        made["seconds"] = round(median(seconds), 1)
    if before and before[1] != learner:  # against the version before, island by island on the same islands
        judged = verdict(table(before[0], before[1]), table(lives, learner))
        made["proven_worse"] = sorted({mark.split()[0] for mark in judged["worse"]})
    elif book["days"].get(day, {}).get("result", {}).get("agent") == learner:
        made |= {k: v for k, v in book["days"][day]["result"].items() if k == "proven_worse"}
    book["days"].setdefault(day, {})["result"] = made


def screen(book: dict, day: str, label: str, lives: list[dict], agent: str) -> None:
    """A generation, all its series together: what each changed copy did against the agent, goal by goal, in islands."""
    good = [r for r in lives if "failed" not in r]
    others = sorted({r["learner"] for r in good if r.get("learner")} - {agent})
    if not label.startswith("gen") or not others or not any(r.get("learner") == agent for r in good):
        return
    copies = []
    for name in others:
        judged = compared(good, agent, name)
        moved: dict = {}
        for mark, row in judged["marks"].items():
            goal, change = mark.split()[0], row["new"] - row["base"]
            moved[goal] = min(change, moved.get(goal, change))  # a goal with two halves: the worse of the two
        told = {share: round(row["new"] - row["base"], 3) for share, row in judged["shares"].items()}
        copies.append({"learner": name, "replaces": judged["replaces"], "moved": moved, "shares": told})
    book.setdefault("screens", {})[label.split("-")[0]] = {"day": day, "agent": agent, "copies": copies}


def focus(book: dict) -> dict | None:
    """What to work on now; see the head of this file."""
    measured = [(day, d["result"]) for day, d in sorted(book["days"].items()) if "result" in d]
    if not measured:
        return None
    day, now = measured[-1]
    screens = [s for s in book.get("screens", {}).values() if s["agent"] == now["agent"]]
    copies = [c for s in screens for c in s["copies"]]
    gaps, held_goals = [], []
    for goal, halves in now["islands"].items():
        held, of = min(halves, key=lambda h: h[0] / h[1] if h[1] else 0)
        need = math.ceil(NEEDED * max(of, COUNTED) - 1e-9)
        if of >= COUNTED and held >= need:
            held_goals.append(int(goal))
            continue
        earlier = [(min(h / n if n else 0 for h, n in r["islands"][goal]), when, r) for when, r in measured[:-1]]
        best = max(earlier, key=lambda e: e[0], default=None)
        gap = {"goal": int(goal), "held": held, "of": of, "short": need - held,
               "proven_worse": goal in now.get("proven_worse", [])}
        if best and of and best[0] > held / of:
            gap["was"] = {"day": best[1], "share": round(best[0], 3)}
        tried = [c["moved"][goal] for c in copies if goal in c["moved"]]
        if tried:
            gap["best_copy"] = max(tried)
        gaps.append(gap)
    gaps.sort(key=lambda g: (-g["short"], g["goal"]))
    return {"day": day, "gaps": gaps, "reached": held_goals,
            "copies": len({c["learner"] for c in copies}), "rounds": len(screens),
            "replaced": sum(c["replaces"] for c in copies)}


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
    parser.add_argument("what", choices=("plan", "work", "screen", "result", "day"))
    parser.add_argument("lives", nargs="*")
    parser.add_argument("--day")
    parser.add_argument("--run")
    parser.add_argument("--learner")
    parser.add_argument("--label", default="")
    parser.add_argument("--before")
    parser.add_argument("--was")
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
    elif args.what == "screen":
        screen(book, day, args.label, lives, args.learner or base())
    else:
        before = (series.read(args.before), args.was) if args.before and args.was else None
        result(book, day, lives, args.learner or base(), before)
    book["days"] = dict(sorted(book["days"].items()))
    book["focus"] = focus(book)
    args.path.write_text(json.dumps(book, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
