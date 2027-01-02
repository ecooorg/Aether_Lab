"""The project day by day, for the Owner's page: who the agent is, what it holds, and the work done.

    python -m island.days count --store DIR [--day D]   # every series of the store that is not counted yet
    python -m island.days refresh [--day D]             # only what follows from the passport and the history
    python -m island.days due [--night]                 # the label and the plan of a measurement, when one is due
    python -m island.days day                           # today in Zurich

Nobody writes a number or a name for the page by hand. Who the agent is comes from `agent/passport.json` and
`agent/history.json`; its numbers come from its lives. Every write makes `agents`, `now` and `focus` anew, and a test
refuses a commit in which they name another agent than the passport does.

The islands `SEEDS` are lived on by every agent, so a changed number means a changed agent or island, not other
islands. They are shown, never used to choose a successor or to train anything. An agent is measured there when it
takes the place of the base, and again at night when its code or the exam has changed: a life is repeated exactly, so
an unchanged agent keeps its numbers. Until that measurement is there, `now` holds the numbers of the series in which
the agent won its place, beside those of the agent before it on the same islands. `days.json` holds counts only and is
public; the lives themselves stay in the private store.

`focus` is what to work on now, made from the counts by nobody's judgement: the goals not reached, the largest gap
first; what the best earlier day had; and what the best changed copy did for each goal.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import math
import re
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
HISTORY = ROOT.parent / "agent" / "history.json"
EXAM = ("world.py", "physics.py", "bench.py", "run.py", "judge.py", "generation.py", "progress.py", "far_world.py",
        "far_laws.py", "far_exam.py", "far_judge.py", "far_run.py")
DAILY = re.compile(r"day-(\d{4}-\d{2}-\d{2})(?:-([0-9a-f]{8}))?")
ARMS = ("forgetful.none,learner.none,random.none,learner.rule,unkept.harm,learner.harm,learner.body,rote.none,"
        "aimless.none,far.learner.none,far.forgetful.none,far.aimless.none")


def base() -> str:
    return json.loads(PASSPORT.read_text(encoding="utf-8"))["learner"]


def digest() -> str:
    """What the agent is made of and what examines it: while this stays, a life would be repeated exactly."""
    told = json.loads(PASSPORT.read_text(encoding="utf-8"))
    files = [*told["code"]["files"], *told["settings"], *([told["network"]["file"]] if told.get("network") else [])]
    made = hashlib.sha256(told["learner"].encode())
    for name in sorted({*files, *(f"island/{name}" for name in EXAM)}):
        made.update(hashlib.sha256((ROOT.parent / name).read_bytes()).digest())
    return made.hexdigest()[:8]


def plan(learner: str) -> str:
    return f"--learners {learner} --lives {ARMS} --seeds {SEEDS}"


def today(now: datetime.datetime | None = None) -> str:
    return (now or datetime.datetime.now(datetime.UTC)).astimezone(ZoneInfo("Europe/Zurich")).date().isoformat()


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"seeds": SEEDS, "days": {}}


def result(book: dict, day: str, lives: list[dict], before: list[dict] | None = None,
           made_of: str | None = None) -> None:
    """A measurement of the agent that lived it; a later one of the same day takes its place."""
    learner = next(r["learner"] for r in lives if r.get("learner") and "failed" not in r)
    plain = [r for r in lived(lives, learner) if r.get("arm") == "learner" and not r.get("change")]
    seconds = [r["seconds"] for r in plain if "seconds" in r]
    made = {"agent": learner, **entry(lives, learner)}
    if seconds:
        made["seconds"] = round(median(seconds), 1)
    if made_of:
        made["digest"] = made_of
    if before:  # against the version before, island by island on the same islands
        was = next(r["learner"] for r in before if r.get("learner") and "failed" not in r)
        judged = verdict(table(before, was), table(lives, learner))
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
        copy = {"learner": name, "replaces": judged["replaces"], "moved": moved, "shares": told}
        if judged["replaces"]:  # what the page tells of a new agent from the hour in which it takes the place
            copy["won"] = {"islands": max(row["islands"] for row in judged["marks"].values()),
                           "before": entry(good, agent), "after": entry(good, name),
                           "shares": {share: [row["base"], row["new"]] for share, row in judged["shares"].items()}}
        copies.append(copy)
    book.setdefault("screens", {})[label.split("-")[0]] = {"day": day, "agent": agent, "copies": copies}


def measured(book: dict, learner: str) -> tuple[str, dict] | None:
    """The latest measurement of an agent on the control islands."""
    found = [(day, d["result"]) for day, d in sorted(book["days"].items())
             if d.get("result", {}).get("agent") == learner]
    return found[-1] if found else None


def agents(book: dict, history: list[dict]) -> list[dict]:
    """Every agent that was the base, oldest first, each with the numbers there are for it."""
    made = []
    for row in history:
        told = {"generation": row["generation"], "name": row["core"], "learner": row["learner"], "since": row["date"]}
        found = measured(book, row["learner"])
        if found:
            told["daily"] = {"day": found[0], "exam": found[1]["exam"], "islands": found[1]["islands"]}
        copies = book.get("screens", {}).get(f"gen{row['generation']}", {}).get("copies", [])
        won = next((c["won"] for c in copies if c["learner"] == row["learner"] and "won" in c), None)
        if won:
            told["won"] = won
        made.append(told)
    return made


def now(made: list[dict]) -> dict:
    """The agent of today and the one before it, side by side on the same islands: on the control islands once the
    agent has been measured there, until then on those on which it won its place."""
    last, before = made[-1], made[-2] if len(made) > 1 else {}
    told = {key: last[key] for key in ("generation", "name", "learner", "since")}
    if before:
        told["before"] = {"name": before["name"]}
    if "won" in last:
        told["shares"] = last["won"]["shares"]
    if "daily" in last:
        told |= {"from": "daily", "day": last["daily"]["day"], "of": 40, "exam": last["daily"]["exam"],
                 "islands": last["daily"]["islands"]}
        if "daily" in before:
            told["before"] |= {"exam": before["daily"]["exam"], "islands": before["daily"]["islands"]}
    elif "won" in last:
        told |= {"from": "replacement", "day": last["since"], "of": last["won"]["islands"], **last["won"]["after"]}
        told["before"] |= last["won"]["before"]
    return told


def focus(book: dict, agent: dict) -> dict | None:
    """What to work on now; see the head of this file. `agent` is what `now` tells."""
    if "islands" not in agent:
        return None
    day = agent["day"]
    earlier_days = [(when, d["result"]) for when, d in sorted(book["days"].items()) if "result" in d and when < day]
    mine = (measured(book, agent["learner"]) or (None, {}))[1] if agent["from"] == "daily" else {}
    screens = [s for s in book.get("screens", {}).values() if s["agent"] == agent["learner"]]
    copies = [c for s in screens for c in s["copies"]]
    gaps, held_goals = [], []
    for goal, halves in agent["islands"].items():
        held, of = min(halves, key=lambda h: h[0] / h[1] if h[1] else 0)
        need = math.ceil(NEEDED * max(of, COUNTED) - 1e-9)
        if of >= COUNTED and held >= need:
            held_goals.append(int(goal))
            continue
        gap = {"goal": int(goal), "held": held, "of": of, "short": need - held,
               "proven_worse": goal in mine.get("proven_worse", [])}
        earlier = [(min(h / n if n else 0 for h, n in r["islands"][goal]), when) for when, r in earlier_days]
        best = max(earlier, key=lambda e: e[0], default=None)
        if agent["from"] == "daily" and best and of and best[0] > held / of:  # only on the same islands
            gap["was"] = {"day": best[1], "share": round(best[0], 3)}
        tried = [c["moved"][goal] for c in copies if goal in c["moved"]]
        if tried:
            gap["best_copy"] = max(tried)
        gaps.append(gap)
    gaps.sort(key=lambda g: (-g["short"], g["goal"]))
    return {"day": day, "agent": agent["name"], "gaps": gaps, "reached": held_goals,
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


def count(book: dict, store: Path, day: str) -> list[str]:
    """Every series of the store that the book does not know, whoever should have counted it. So a lost or cancelled
    run of the workflow loses nothing: the next one finds what is left. The labels counted now."""
    known = {run for d in book["days"].values() for run in d.get("work", {}).get("runs", [])}
    oldest = min(map(int, known), default=0)
    new = []
    for folder in sorted(store.iterdir()):
        label, _, run = folder.name.rpartition("-")
        path = folder / "lives.json.gz"
        if run.isdigit() and run not in known and int(run) >= oldest and path.exists():
            new.append((int(run), label, path))
    for run, label, path in sorted(new):
        lives = series.read(path)
        work(book, day, str(run), lives, base())
        daily = DAILY.fullmatch(label)
        if daily and any("failed" not in r for r in lives):
            learner = next(r["learner"] for r in lives if r.get("learner") and "failed" not in r)
            result(book, daily[1], lives, lives_before(book, store, daily[1], learner), daily[2])
    for generation in sorted({m[0] for _, label, _ in new if (m := re.match(r"gen\d+(?=-)", label))}):
        lives = [life for path in sorted(store.glob(f"{generation}-*/lives.json.gz")) for life in series.read(path)]
        # the base of that generation, which may have been replaced since
        asked = json.loads((ROOT / "generations.json").read_text(encoding="utf-8"))["screens"]
        tried = {c["learner"] for s in asked if f"gen{s['generation']}" == generation for c in s["candidates"]}
        others = {r["learner"] for r in lives if r.get("learner")} - tried
        if len(others) == 1:
            screen(book, day, generation, lives, others.pop())
    return [label for _, label, _ in sorted(new)]


def lives_before(book: dict, store: Path, day: str, learner: str) -> list[dict] | None:
    """The lives of the version before on the control islands, when the agent has changed."""
    was = [d["result"]["agent"] for when, d in sorted(book["days"].items())
           if when < day and "result" in d and d["result"]["agent"] != learner]
    for path in sorted(store.glob("day-*/lives.json.gz"), reverse=True) if was else []:
        lives = series.read(path)
        if any(r.get("learner") == was[-1] for r in lives):
            return [r for r in lives if r.get("learner") == was[-1]]
    return None


def refresh(book: dict, day: str) -> None:
    """Everything that follows from the passport, the history and the counts. An agent measured before and unchanged
    keeps its numbers today, and the day they were lived on is told."""
    found = measured(book, base())
    if found and day > found[0] and "result" not in book["days"].get(day, {}):
        book["days"].setdefault(day, {})["result"] = {**found[1], "lived": found[1].get("lived", found[0])}
    for when, d in book["days"].items():  # when a mark is read by a new rule, the agent has not moved: the newest
        was = d.get("result")  # reading of the same lives holds for all the days of that agent
        found = measured(book, was["agent"]) if was else None
        if found and when < found[0] and was["exam"] == found[1]["exam"]:
            was["islands"] = found[1]["islands"]
    book["days"] = dict(sorted(book["days"].items()))
    book["agents"] = agents(book, json.loads(HISTORY.read_text(encoding="utf-8")))
    book["now"] = now(book["agents"])
    book["focus"] = focus(book, book["now"])


def due(book: dict, day: str, night: bool) -> dict | None:
    """The series to start, or nothing: at once for an agent never measured; at night also when its code or the exam
    has changed since (`digest`)."""
    found, made_of = measured(book, base()), digest()
    if found and (not night or found[1].get("digest") == made_of):
        return None
    return {"label": f"day-{day}-{made_of}", "plan": plan(base())}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("what", choices=("count", "refresh", "due", "day"))
    parser.add_argument("--store", type=Path)
    parser.add_argument("--day")
    parser.add_argument("--night", action="store_true")
    parser.add_argument("--path", type=Path, default=PATH)
    args = parser.parse_args()
    day = args.day or today()
    if args.what == "day":
        print(day)
        return
    book = load(args.path)
    if args.what == "due":
        print(json.dumps(due(book, day, args.night) or {}))
        return
    if args.what == "count":
        print("counted:", ", ".join(count(book, args.store, day)) or "nothing new")
    refresh(book, day)
    args.path.write_text(json.dumps(book, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
