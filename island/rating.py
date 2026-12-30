"""The rating of every agent that ever lived on the island, over all the lives kept.

`python -m island.rating store/*/lives.json > AGENT_RATING.md`

Islands differ in how hard they are, so the exam of day 7 is not compared as it stands: each island's own hardness is
taken out first (every exam is read as agent plus island, fitted over all lives of one kind of island). The bars are
shares of islands held, with one island more imagined held and one missed, so that a few lucky islands do not lead. An
agent is a learner with its switches; the same life lived twice counts once. Code changed between series, so an old row
tells of the agent as it was then. This rating chooses whom to ask again; it proves nothing by itself.
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from . import breeder

BARS = ("ranking", "noise", "no fall", "anew", "initiative")
ENOUGH = 16  # islands before an agent is rated beside the others and not only listed
KINDS = ("near", "far", "late")
# Names of leaders, given once and never moved to another agent: a number changes with each rating, a name does not
NAMES = {
    "finder.barren+births+diary+habit+hard+hindsight+hunger+out+r"
    "echeck+revise+stirred+unstuck": "Vega",
    "finder.barren+diary+eclipse+hard+hindsight+hunger+inquest+le"
    "tgo+out+recheck+rested+revise+stirred+unstuck": "Altair",
    "finder.barren+diary+glance+hard+hindsight+hunger+inquest+out"
    "+recheck+rested+silence+stirred+unstuck": "Sirius",
    "ideas.hard+hindsight+hunger+out+rested": "Rigel",
    "ideas.hard+hindsight+hunger+rested": "Capella",
    "finder.diary+hindsight+hunger+inquest+letter+out+recheck+revise+stirred+unstuck": "Deneb",
}


def agent(learner: str) -> str:
    kind, dot, parts = learner.partition(".")
    return kind + dot + "+".join(sorted(p for p in parts.split("+") if p))


def read(paths: list) -> dict:
    """(kind of island, agent, arm, change, seed) -> life: the usual week only, the last copy of a life lived twice."""
    out: dict = {}
    for path in sorted(paths, key=lambda p: Path(p).parent.name.rsplit("-", 1)[-1]):
        for r in json.loads(Path(path).read_text(encoding="utf-8")):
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


def table(lives: dict, kind: str) -> list:
    """One row for each agent that lived unchanged on this kind of island."""
    own = {(a, s): r for (k, a, arm, change, s), r in lives.items() if k == kind and arm == "learner" and not change}
    if not own:
        return []
    exam = levels({key: r["exams"]["7"]["all"] for key, r in own.items()})
    held: dict = defaultdict(lambda: defaultdict(list))
    for (who, seed), r in own.items():
        values = breeder.held(r, lives.get((kind, who, "learner", "rule", seed)),
                              lives.get((kind, who, "aimless", None, seed)))
        for bar, value in zip(BARS, values, strict=True):
            if value is not None:
                held[who][bar].append(value)
    rows = []
    for who, level in exam.items():
        shares = {bar: (sum(v) + 1) / (len(v) + 2) for bar, v in held[who].items()}
        islands = sum(a == who for a, _ in own)
        whole = sum(shares.values()) + level
        rows.append({"agent": who, "islands": islands, "exam": level, "held": {b: (sum(v), len(v))
                     for b, v in held[who].items()}, "full": len(shares) == len(BARS),
                     "score": whole / (len(shares) + 1)})
    return sorted(rows, key=lambda r: (r["score"], r["islands"], r["agent"]), reverse=True)


def rated(rows: list) -> list:
    """Those that can be set beside each other: enough islands and every bar measured."""
    return [r for r in rows if r["islands"] >= ENOUGH and r["full"]]


def written(rows: list, numbers: dict) -> str:
    lines = ["| # | Agent | Score | Exam | " + " | ".join(BARS) + " | Islands |",
             "| --- | --- | --- | --- |" + " --- |" * (len(BARS) + 1)]
    for place, r in enumerate(rows, 1):
        cells = [f"{r['held'][b][0]}/{r['held'][b][1]}" if b in r["held"] else "-" for b in BARS]
        lines.append(f"| {place} | {label(r['agent'], numbers)} | {r['score']:.3f} | {r['exam']:.3f} "
                     f"| {' | '.join(cells)} | {r['islands']} |")
    return "\n".join(lines)


def label(who: str, numbers: dict) -> str:
    return NAMES.get(who) or f"A{numbers[who]}"


def page(lives: dict) -> str:
    tables = {kind: table(lives, kind) for kind in KINDS}
    near = tables["near"]
    best = rated(near)
    others = [r for r in near if r not in best]
    first = best[:30] + others[:15]
    every = [r for kind in KINDS for r in (first if kind == "near" else tables[kind][:15])]
    numbers: dict = {}
    for r in every:
        numbers.setdefault(r["agent"], len(numbers) + 1)
    out = ["# Rating of agents",
           "",
           "Made by the Lab's `island/rating.py` from every life kept; do not edit by hand. **Score** is the mean of",
           "the exam and the five bars' shares. **Exam** is the exam of day 7 with each island's hardness taken out.",
           "The other columns are islands held of islands measured. A place here chooses whom to ask again, it proves",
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
