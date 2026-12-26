"""Runs the chains of one session, or an exam on a closed set. Has no access to secrets, network or files of others.

    python -m world.session.run --input <bundle> --genesis <folder> --reverse <folder> --out <folder>
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from world.checker import Checker
from world.formats import BOARD_VERSION, check
from world.language import LANGUAGE_VERSION, ProgramError, write
from world.pack.load import EXTRA, SHOWN, Entry
from world.session import board as boards
from world.session import experiments
from world.session.halves import Answer, Goal, Result, View, load
from world.session.tools import Meter, Tools

ROUNDS = 20  # of talk between Critic and Solver
MARGIN = 1.02  # chains stop at their limits; a single calculation may overrun a little


@dataclass
class Finished:
    board: boards.Board
    meter: Meter
    totals: dict[str, int]
    forecast_error: float | None
    results: list[Result]


class Desk:
    """Holds what the agent knows of every sequence and passes on its questions."""

    def __init__(self, checker: Checker, board: boards.Board, questions: int) -> None:
        self.checker, self.board, self.left = checker, board, questions
        families = checker.families()
        self.views = {name: View(name, families[name], terms) for name, terms in checker.shown().items()}
        self._asked: dict[str, dict[int, int]] = {}

    def ask(self, sequence: str, position: int, disagreeing: int = 0) -> int | None:
        """The term at ``position``. Known terms grow only without a gap; the caller sees the answer anyway."""
        asked = self._asked.setdefault(sequence, {})
        if position in asked:
            return asked[position]
        if self.left <= 0 or position not in range(SHOWN, SHOWN + EXTRA):
            return None
        self.left -= 1
        term = self.checker.ask(sequence, position)
        self.board.post("solver", "question", {"sequence": sequence, "position": position, "disagreeing": disagreeing})
        asked[position] = term
        view = self.views[sequence]
        terms = list(view.terms)
        while len(terms) in asked:
            terms.append(asked[len(terms)])
        self.views[sequence] = View(view.id, view.family, tuple(terms), dict(asked))
        return term


def session(
    genesis: Any,
    reverse: Any,
    entries: Sequence[Entry],
    *,
    number: int,
    budget: int,
    goals: int,
    questions: int,
    exam: bool = False,
) -> Finished:
    """One session. In an exam every sequence is a goal, nothing is learned and no verdict is told."""
    meter = Meter(budget)
    board = boards.Board(number, lambda: meter.total)
    checker = Checker(entries, open_verdicts=not exam)
    desk = Desk(checker, board, questions)
    shares = reverse.shares()

    def tools(chain: str) -> Tools:
        return Tools(meter, chain, int(budget * shares[chain]))

    views = list(desk.views.values())
    if exam:
        chances = reverse.forecast(views, tools("explorer"))
        chosen = [Goal(view.id, chance) for view, chance in zip(views, chances, strict=True)]
    else:
        chosen = reverse.explore(views, goals, tools("explorer"))
        if len({goal.id for goal in chosen}) != len(chosen) or len(chosen) > goals:
            raise ValueError("the Explorer gave a goal twice or too many goals")
    ahead = getattr(reverse, "foretell_doubt", dict)()
    chosen = [replace(goal, doubt=ahead.get(goal.id)) for goal in chosen]
    goal_of: dict[str, tuple[Goal, str]] = {}
    for goal in chosen:
        body = {"sequence": goal.id, "family": desk.views[goal.id].family, "forecast": round(goal.forecast, 4),
                "reason": goal.reason}
        if goal.doubt is not None:
            body["doubt"] = round(goal.doubt, 4)
        goal_of[goal.id] = goal, board.post("explorer", "goal", body)

    others = [] if exam else [view for view in views if view.id not in goal_of]
    solving = tools("solver")
    if not exam and hasattr(genesis, "invent"):  # steps for own tasks are kept back in practice
        solving = Tools(meter, "solver", int(budget * max(0.0, shares["solver"] - experiments.TASK_SHARE)))
    answers = {a.id: a for a in genesis.solve(
        [replace(desk.views[g.id], forecast=g.forecast) for g in chosen], others, desk.ask, solving)}
    doubting = tools("critic")
    doubts = reverse.criticise([a for a in answers.values() if a.program is not None], desk.views, doubting)
    for _ in range(ROUNDS):  # the Solver asks, corrects or withdraws; the Critic looks again
        changed = genesis.reconsider(doubts, desk.ask, solving)
        answers.update({answer.id: answer for answer in changed})
        if not doubts or not changed:
            break
        doubts = reverse.criticise([a for a in answers.values() if a.program is not None], desk.views, doubting)
    doubted = {doubt.id: doubt for doubt in doubts}

    results = []
    for goal in chosen:
        answers.setdefault(goal.id, Answer(goal.id, None))
    for name, answer in sorted(answers.items()):
        results.append(settle(name, answer, goal_of, doubted, desk, board, checker, genesis.pieces, exam))
    told: dict[str, int] = {}
    if not exam:
        genesis.learn(results)
        reverse.learn(results)
        before = meter.total
        whole = Tools(meter, "solver", int(budget * shares["solver"]) - solving.spent)
        told = experiment(genesis, checker, board, meter, whole)
        spare = max(0, whole.left - (meter.total - before))  # what the Solver left is for the Dreamer
        dreaming = Tools(meter, "dreamer", int(budget * shares["dreamer"]) + spare)
        for sender, kind, body, source in genesis.dream(dreaming).messages:
            board.post(sender, kind, body, source=source)
        for sender, kind, body, source in reverse.feel(meter.left / budget).messages:
            board.post(sender, kind, body, source=source)
    if meter.total > budget * MARGIN:
        raise RuntimeError(f"{meter.total} steps used of {budget}")
    totals = checker.totals()
    errors = [(r.goal.forecast - (r.verdict == "match")) ** 2 for r in results if r.goal] if not exam else []
    return Finished(
        board,
        meter,
        {
            "goals": len(chosen),
            "answers": totals["answers"],
            "matches": totals["match"],
            "refuted": totals["refuted"],
            "failed": totals["failed"],
            "questions": totals["questions"],
            "by_the_way": sum(r.answer.by_the_way and r.verdict == "match" for r in results),
            "guesses": sum(r.answer.program is not None and not r.answer.sure for r in results),
            "guesses_right": sum(not r.answer.sure and r.verdict == "match" for r in results),
            **told,
        },
        round(sum(errors) / len(errors), 6) if errors else None,
        results,
    )


def experiment(genesis: Any, checker: Checker, board: boards.Board, meter: Meter, spare: Tools) -> dict[str, int]:
    """What the agent asks for by itself after a session. Both kinds are optional for a version."""
    count = dict.fromkeys(("checks", "links", "own_tasks", "own_solved"), 0)
    if hasattr(genesis, "claim"):
        held = []
        for link in genesis.claim()[: experiments.MOST_CHECKS]:
            try:
                holds = checker.check_link(link)
            except experiments.NotAllowed:
                continue
            count["checks"] += 1
            count["links"] += holds
            held.append((link, holds))
            body = {"source": link.source, "target": link.target, "program": write(link.program),
                    "stride": link.stride, "offset": link.offset, "holds": holds}
            board.post("world", "check", body)
        genesis.learn_links(held)
    if hasattr(genesis, "invent"):
        posed: dict[str, tuple[experiments.Task, tuple[int, ...]]] = {}
        seen = set()
        for task in genesis.invent():
            try:
                terms = experiments.pose(task)
            except (experiments.NotAllowed, ProgramError):
                continue
            if terms not in seen and len(posed) < experiments.MOST_TASKS:
                seen.add(terms)
                posed[f"T{len(posed) + 1:06d}"] = task, terms
        views = [View(name, "own", terms[:SHOWN]) for name, (_, terms) in posed.items()]
        tools = Tools(meter, "dreamer", min(spare.left, int(meter.budget * experiments.TASK_SHARE)))
        given = {answer.id: answer for answer in genesis.solve_own(views, tools)}
        results = []
        for name, (task, terms) in posed.items():
            answer = given.get(name, Answer(name, None))
            right = answer.program is not None and experiments.solves(answer.program, terms, genesis.pieces)
            count["own_tasks"] += 1
            count["own_solved"] += right
            results.append((answer, right))
            body = {"program": write(task.program), "first": list(task.first), "solved": right,
                    "answer": None if answer.program is None else write(answer.program)}
            board.post("world", "task", body)
        genesis.learn_own(results)
    return count


def settle(name: str, answer: Answer, goal_of: Mapping, doubted: Mapping, desk: Desk, board: boards.Board,
           checker: Checker, pieces: Mapping, exam: bool) -> Result:
    """Posts one answer with its doubt and gets the verdict of the world."""
    goal, to = goal_of.get(name, (None, "m-0000000"))
    text = None if answer.program is None else write(answer.program)
    message = board.post(
        "solver", "answer",
        {"sequence": name, "program": text, "size": answer.size, "cost": round(answer.cost, 3), "steps": answer.steps,
         "closeness": round(answer.closeness, 4), "by_the_way": answer.by_the_way},
        to=to,
    )
    if name in doubted:
        doubt = doubted[name]
        rival = None if doubt.rival is None else write(doubt.rival)
        board.post("critic", "doubt", {"chance_wrong": round(doubt.chance_wrong, 4), "rival": rival}, to=message)
    if text is not None and not answer.sure:
        board.post("critic", "opinion", {"trust": "doubtful"}, to=message)
    verdict = None
    if text is not None:
        judged = checker.answer(name, text, pieces)
        if not exam and judged is not None:
            verdict = judged.verdict
            board.post("world", "result", {"verdict": judged.verdict, "first_wrong": judged.first_wrong,
                                           "reason": judged.reason}, to=message)
    return Result(desk.views[name], goal, answer, verdict)


def journal(half: str, task: Mapping, done: Finished) -> dict:
    used = done.meter.used
    row = {
        "schema": "world-journal@1",
        "kind": "session",
        "session": task["session"],
        "half": half,
        "commits": task["commits"],
        "world": {"pack": task["pack"], "language": LANGUAGE_VERSION, "board": BOARD_VERSION},
        "seed": task["seed"],
        "budget": task["budget"],
        "steps": {chain: used.get(chain, 0) for chain in ("explorer", "solver", "critic", "dreamer")},
        "totals": done.totals,
        "forecast_error": done.forecast_error,
        "board_sha256": boards.digest(done.board.messages),
        "note": task.get("note", ""),
    }
    check(row, "journal-row")
    return row


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--genesis", type=Path, required=True, help="champion/ or challenger/ of Aether_Genesis")
    parser.add_argument("--reverse", type=Path, required=True, help="champion/ or challenger/ of Aether_Reverse")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    task = json.loads((args.input / "task.json").read_text(encoding="utf-8"))
    entries = [Entry(row["id"], row["use"], row["family"], tuple(row["terms"]))
               for row in map(json.loads, (args.input / "entries.jsonl").read_text(encoding="utf-8").splitlines())]
    halves = {
        half: load(half, folder, folder / "memory", task["seed"], task.get("without", {}).get(half, ()))
        for half, folder in (("genesis", args.genesis), ("reverse", args.reverse))
    }
    done = session(halves["genesis"], halves["reverse"], entries, number=task["session"], budget=task["budget"],
                   goals=task["goals"], questions=task["questions"])
    args.out.mkdir(parents=True, exist_ok=True)
    boards.store(args.out / "board.jsonl.gz", done.board.messages)
    for half, one in halves.items():
        (args.out / half / "memory").mkdir(parents=True, exist_ok=True)
        one.save(args.out / half / "memory")
        state = {"schema": "world-memory@1", "session": task["session"], "pack": task["pack"],
                 "language": LANGUAGE_VERSION}
        text = json.dumps(state, sort_keys=True) + "\n"
        (args.out / half / "memory" / "state.json").write_text(text, encoding="utf-8")
        row = journal(half, task, done)
        (args.out / half / "row.json").write_text(json.dumps(row, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"totals": done.totals, "steps": done.meter.used, "forecast_error": done.forecast_error}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
