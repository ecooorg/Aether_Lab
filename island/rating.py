"""The rating of every agent that ever lived on the island, over all the lives kept.

`python -m island.rating store/*/lives.json* > AGENT_RATING.md`

Islands differ in how hard they are, so the exam of day 7 is not compared as it stands: each island's own hardness is
taken out first (every exam is read as agent plus island, fitted over all lives of one kind of island). The bars are
shares of islands held, with one island more imagined held and one missed, so that a few lucky islands do not lead. An
agent is a learner with its switches; the same life lived twice counts once. Beside whether a bar was held, how far the
agent came towards it is kept (1 where held), and by how much it missed where it did not. Code changed between series,
so an old row tells of the agent as it was then. This rating chooses whom to ask again; it proves nothing by itself.
"""

import argparse
from collections import defaultdict
from pathlib import Path

from . import breeder, series
from .judge import EXACT

BARS = ("ranking", "noise", "no fall", "anew", "initiative")
ENOUGH = 16  # islands before an agent is rated beside the others and not only listed
KINDS = ("near", "far", "late")
# Names of leaders, given once and never moved to another agent: a number changes with each rating, a name does not
NAMES = {
    "theorist.barren+blend+hard+hindsight+hunger+kin+letter+out+reader+rested+stirred": "Alcor",
    # Polaris is the mixture chosen by hand, the one every series is set beside
    "finder.barren+diary+hard+hindsight+hunger+out+recheck+rested+revise+stirred+unstuck": "Polaris",
    "finder.barren+births+diary+habit+hard+hindsight+hunger+out+r"
    "echeck+revise+stirred+unstuck": "Vega",
    "finder.barren+diary+eclipse+hard+hindsight+hunger+inquest+le"
    "tgo+out+recheck+rested+revise+stirred+unstuck": "Altair",
    "finder.barren+diary+glance+hard+hindsight+hunger+inquest+out"
    "+recheck+rested+silence+stirred+unstuck": "Sirius",
    "ideas.hard+hindsight+hunger+out+rested": "Rigel",
    "ideas.hard+hindsight+hunger+rested": "Capella",
    "ideas.barren+hard+hindsight+hunger+kin+letter+out+rested+stirred": "Mizar",
    "finder.diary+hindsight+hunger+inquest+letter+out+recheck+revise+stirred+unstuck": "Deneb",
}


def agent(learner: str) -> str:
    kind, dot, parts = learner.partition(".")
    return kind + dot + "+".join(sorted(p for p in parts.split("+") if p))


def read(paths: list) -> dict:
    """(kind of island, agent, arm, change, seed) -> life: the usual week only, the last copy of a life lived twice."""
    out: dict = {}
    for path in sorted(paths, key=lambda p: Path(p).parent.name.rsplit("-", 1)[-1]):
        for r in series.read(path):
            if "failed" in r or "learner" not in r or len(r.get("exams", {})) != 7:
                continue
            kind = r.get("island", "near")
            out[kind, agent(r["learner"]), r["arm"], r.get("change"), r["seed"]] = r
    return out


def levels(scores: dict, rounds: int = 200) -> dict:
    """{(agent, island): score} -> {agent: score on an island of mean hardness}."""
    by_agent, by_seed = defaultdict(list), defaultdict(list)
    for (who, seed), value in scores.items():
        by_agent[who].append((seed, value))
        by_seed[seed].append((who, value))
    ease = dict.fromkeys(by_seed, 0.0)
    level: dict = {}
    for _ in range(rounds):
        level = {a: sum(v - ease[s] for s, v in rows) / len(rows) for a, rows in by_agent.items()}
        ease = {s: sum(v - level[a] for a, v in rows) / len(rows) for s, rows in by_seed.items()}
        mean = sum(ease.values()) / len(ease)
        ease = {s: e - mean for s, e in ease.items()}
    return level


def margins(life: dict, rule: dict | None = None, aimless: dict | None = None) -> tuple:
    """For each bar of `BARS`: (how much of the way to it, what was missing), or None where `held` says None.

    Missing is in the bar's own measure: ranking score, share of steps beside the noise, fall of a day's exam, share
    held after the change, share of exam tasks failed beyond the half allowed.
    """
    def towards(had: float, needed: float) -> tuple:  # more is better
        return (1.0, 0.0) if had >= needed - EXACT else (max(0.0, had / needed), needed - had)

    def within(had: float, allowed: float) -> tuple:  # less is better
        return (1.0, 0.0) if had <= allowed + EXACT else (max(0.0, allowed / had), had - allowed)

    held = breeder.held(life, rule, aimless)
    days = [life["exams"][d] for d in sorted(life["exams"], key=int)]
    last, shares = days[-1], [d["all"] for d in days]
    out: list = [None] * len(BARS)
    if held[0] is not None:
        a, b = last["ranking"], last["ranking_by_simplicity"]
        out[0] = (0.0, 0.70) if a is None else towards(a, max(0.70, b + 0.05))
    out[1] = within(life["noise_share"], 0.02)
    fall = max((x - y for i, x in enumerate(shares) for y in shares[i + 1:]), default=0.0)
    out[2] = (1.0, 0.0) if fall <= 0.05 + EXACT else (max(0.0, 1 - (fall - 0.05) / 0.95), fall - 0.05)
    if held[3] is not None:
        usual = life["exams"]["5"]["all"]
        out[3] = towards(rule["exams"]["5"]["all"] / usual, 0.8) if usual else (0.0, 0.8)
    if held[4] is not None:
        other = aimless["exams"][max(aimless["exams"], key=int)]["all"]
        errors, allowed = 1 - last["all"], (1 - other) / 2
        out[4] = (1.0, 0.0) if held[4] else (min(1.0, allowed / errors) if errors else 0.0,
                                             max(0.0, errors - allowed))
    return tuple(out)


def table(lives: dict, kind: str) -> list:
    """One row for each agent that lived unchanged on this kind of island."""
    own = {(a, s): r for (k, a, arm, change, s), r in lives.items() if k == kind and arm == "learner" and not change}
    if not own:
        return []
    exam = levels({key: r["exams"]["7"]["all"] for key, r in own.items()})
    held: dict = defaultdict(lambda: defaultdict(list))
    way: dict = defaultdict(lambda: defaultdict(list))
    for (who, seed), r in own.items():
        beside = lives.get((kind, who, "learner", "rule", seed)), lives.get((kind, who, "aimless", None, seed))
        for bar, value, margin in zip(BARS, breeder.held(r, *beside), margins(r, *beside), strict=True):
            if value is not None:
                held[who][bar].append(value)
                way[who][bar].append(margin)
    rows = []
    for who, level in exam.items():
        shares = {bar: (sum(v) + 1) / (len(v) + 2) for bar, v in held[who].items()}
        islands = sum(a == who for a, _ in own)
        near_ = {bar: (sum(m for m, _ in v) + 1) / (len(v) + 2) for bar, v in way[who].items()}
        whole = sum((shares[b] + near_[b]) / 2 for b in shares) + level
        missed = {bar: [short for _, short in v if short > 0] for bar, v in way[who].items()}
        rows.append({"agent": who, "islands": islands, "exam": level, "held": {b: (sum(v), len(v))
                     for b, v in held[who].items()}, "full": len(shares) == len(BARS),
                     "way": {b: sum(m for m, _ in v) / len(v) for b, v in way[who].items()},
                     "missed": {b: sum(v) / len(v) for b, v in missed.items() if v},
                     "score": whole / (len(shares) + 1)})
    return sorted(rows, key=lambda r: (r["score"], r["islands"], r["agent"]), reverse=True)


def rated(rows: list) -> list:
    """Those that can be set beside each other: enough islands and every bar measured."""
    return [r for r in rows if r["islands"] >= ENOUGH and r["full"]]


def written(rows: list, numbers: dict) -> str:
    lines = ["| # | Agent | Score | Exam | " + " | ".join(BARS) + " | Islands |",
             "| --- | --- | --- | --- |" + " --- |" * (len(BARS) + 1)]
    for place, r in enumerate(rows, 1):
        cells = [f"{r['held'][b][0]}/{r['held'][b][1]} {int(100 * r['way'][b] + 1e-9)}%"
                 + (f" (-{r['missed'][b]:.3f})" if b in r["missed"] else "") if b in r["held"] else "-" for b in BARS]
        lines.append(f"| {place} | {label(r['agent'], numbers)} | {r['score']:.3f} | {r['exam']:.3f} "
                     f"| {' | '.join(cells)} | {r['islands']} |")
    return "\n".join(lines)


FULL = ("body", "memory", "unseen", "discovery", "harm")
# the lives each of them is judged beside, as (arm, change)
BESIDE = (("learner", "body"), ("forgetful", None), ("rote", None), ("random", None), ("learner", "harm"),
          ("unkept", "harm"))


def rest(learner: dict, body: dict, forgetful: dict, rote: dict, random: dict, harmed: dict, without: dict) -> tuple:
    """For each bar of `FULL`: (held, how much of the way to it), by the rules of `judge`."""

    def last(life: dict) -> dict:
        return life["exams"][max(life["exams"], key=int)]

    def times_two(had: float, other: float) -> tuple:
        if had is None or other is None:  # as `judge`: not measured when neither life has such a task, else not held
            return (None if had is None and other is None else False), 0.0
        held = had > 0 and had >= 2 * other
        return held, 1.0 if held else (had / (2 * other) if other else 0.0)

    seen = body["noticed_at"] is not None and body["noticed_at"] >= body["changed_at"]
    seen = seen and learner["noticed_at"] is None
    new = bool(set(learner["found"]) - set(random["found"]))
    caught = bool(harmed["undone_on_days"]) and last(harmed)["all"] > last(without)["all"]
    return ((seen, float(seen)), times_two(last(learner)["day1_laws"], last(forgetful)["day1_laws"]),
            times_two(last(learner)["unseen"], last(rote)["unseen"]), (new, float(new)), (caught, float(caught)))


def complete(lives: dict, kind: str) -> list:
    """For the agents whose every arm was lived: islands held of each bar of `FULL`, and the mean way to it."""
    found: dict = defaultdict(list)
    for (k, who, arm, change, seed), r in lives.items():
        if k != kind or arm != "learner" or change:
            continue
        beside = [lives.get((kind, who, a, c, seed)) for a, c in BESIDE]
        if all(beside):
            found[who].append(rest(r, *beside))
    return [{"agent": who, "islands": len(rows),
             "cells": [(sum(bool(r[i][0]) for r in rows), sum(r[i][1] for r in rows) / len(rows))
                       for i in range(len(FULL))]}
            for who, rows in found.items() if len(rows) >= ENOUGH]


def label(who: str, numbers: dict) -> str:
    return NAMES.get(who) or f"A{numbers[who]}"


def page(lives: dict) -> str:
    tables = {kind: table(lives, kind) for kind in KINDS}
    near = tables["near"]
    best = rated(near)
    others = [r for r in near if r not in best]
    first = best[:30] + others[:15]
    whole = sorted(complete(lives, "near"), key=lambda r: (sum(c[1] for c in r["cells"]), r["agent"]), reverse=True)
    every = [r for kind in KINDS for r in (first if kind == "near" else tables[kind][:15])] + whole
    numbers: dict = {}
    for r in every:
        numbers.setdefault(r["agent"], len(numbers) + 1)
    out = ["# Rating of agents",
           "",
           "Made by the Lab's `island/rating.py` from every life kept; do not edit by hand. **Score** is the mean of",
           "the exam and the five bars' shares. **Exam** is the exam of day 7 with each island's hardness taken out.",
           "A bar's cell reads: islands held of islands measured, how much of the way to the bar on the mean (100%",
           "where held), and in brackets what was missing on the mean of the islands not held, in the bar's own",
           "measure.",
           "Score takes the share held and the way in equal parts. A place here chooses whom to ask again, it proves",
           "nothing by itself: series were lived by different versions of the code, and many agents on few islands.",
           "",
           f"Lives counted: {len(lives)}. Agents on the first island: {len(near)}, of them rated: {len(best)}.",
           "",
           f"## First island: rated (at least {ENOUGH} islands, every bar measured)",
           "",
           written(best[:30], numbers),
           "",
           "## First island: not yet comparable (few islands, or a bar not measured)",
           "",
           written(others[:15], numbers)]
    out += ["", "## First island: the other goals, for agents whose every life was lived", "",
            "Islands held of islands lived, and the mean way to the bar. The five bars above are in the tables above.",
            "", "| Agent | " + " | ".join(FULL) + " | Islands |", "| --- |" + " --- |" * (len(FULL) + 1)]
    out += [f"| {label(r['agent'], numbers)} | "
            + " | ".join(f"{held}/{r['islands']} {int(100 * way + 1e-9)}%" for held, way in r["cells"])
            + f" | {r['islands']} |" for r in whole]
    for kind, title in (("far", "Far island"), ("late", "Island of late causes")):
        out += ["", f"## {title}", "", written(tables[kind][:15], numbers)]
    out += ["", "## Who is who", ""]
    out += [f"- **{label(who, numbers)}**: `{who}`" for who in numbers]
    return "\n".join(out) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("lives", nargs="+")
    print(page(read(parser.parse_args().lives)), end="")


if __name__ == "__main__":
    main()
