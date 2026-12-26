"""Critic and Solver talk in rounds; guesses are kept apart from claims."""

from __future__ import annotations

from collections import Counter
from dataclasses import replace

from tests.test_world_session import PLAIN, world
from world.compare.exam import mark, sit
from world.session.halves import Doubt, load
from world.session.run import ROUNDS, session


class Doubting:
    """The plain Reverse with a Critic that finds every fourth answer wrong."""

    def __init__(self, inner):
        self._inner, self.rounds = inner, 0

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def criticise(self, answers, views, tools):
        self.rounds += 1
        self.views = views
        return [Doubt(a.id, 0.9 if int(a.id[1:]) % 4 == 0 else 0.1) for a in answers]


class Listening:
    """The plain Genesis; asks once about every doubted answer, then withholds it."""

    def __init__(self, inner, endless=False):
        self._inner, self._asked, self._endless = inner, set(), endless

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def solve(self, goals, others, ask, tools):
        self.given = {a.id: a for a in self._inner.solve(goals, [], ask, tools)}
        return list(self.given.values())

    def reconsider(self, doubts, ask, tools):
        if self._endless:
            return list(self.given.values())[:1]
        new = [d.id for d in doubts if d.chance_wrong > 0.5 and d.id not in self._asked]
        for name in new:
            self._asked.add(name)
            ask(name, 14)
        return [replace(self.given[name], sure=False) for name in new]


def play(endless=False, exam=False):
    entries = world(120, use="tuning-a" if exam else "practice")
    halves = [load(half, PLAIN / half, None, 1) for half in ("genesis", "reverse")]
    genesis, reverse = Listening(halves[0], endless), Doubting(halves[1])
    if exam:
        return mark(sit(genesis, reverse, entries, budget=3_000_000, questions=200), entries), None
    return session(genesis, reverse, entries, number=1, budget=3_000_000, goals=100, questions=200), reverse


def test_doubts_lead_to_questions_and_guesses():
    done, reverse = play()
    kinds = Counter(m["kind"] for m in done.board.messages)
    assert reverse.rounds == 2 and kinds["opinion"] == done.totals["guesses"] > 5
    assert 0 < done.totals["guesses_right"] <= done.totals["guesses"] < done.totals["answers"]
    asked = [view for view in reverse.views.values() if view.asked]
    assert asked and all(set(view.asked) == {14} and len(view.terms) == 12 for view in asked)
    assert any(r.verdict == "match" and not r.answer.sure for r in done.results)  # learned from all the same


def test_a_guess_is_no_claim_in_an_exam():
    outcome, _ = play(exam=True)
    assert 0 < outcome["answers"] < 100
    assert all(not right for name, right in outcome["matched"].items() if int(name[1:]) % 4 == 0)


def test_the_talk_ends():
    _, reverse = play(endless=True)
    assert reverse.rounds == ROUNDS + 1
