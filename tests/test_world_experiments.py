"""Links are checked and own tasks judged by the world, without telling hidden terms."""

from __future__ import annotations

import pytest

from tests.test_world_session import PLAIN, world
from world.checker import Checker, Refused
from world.language import read
from world.language.reader import read_with
from world.pack.load import Entry
from world.session.experiments import LINK_NAMES, Link, NotAllowed, Task, check_link, derive, pose
from world.session.halves import Answer, load
from world.session.run import session


def entry(k, rule, use="practice", count=36):
    return Entry(f"A{k:06d}", use, "f01", tuple(rule(n) for n in range(count)))


ALL = {e.id: e for e in (
    entry(1, lambda n: n * n + 1),
    entry(2, lambda n: sum(k * k + 1 for k in range(n + 1))),
    entry(3, lambda n: 2 * n + 1),
    entry(4, lambda n: (2 * n) ** 2 + 1, count=18),
    entry(5, lambda n: sum(k * k + 1 for k in range(n + 1)) + (n > 15)),
    entry(6, lambda n: n * n + 1, use="probe"),
    entry(7, lambda n: n * n + 2),
)}


def link(source, target, text, stride=1, offset=0):
    return Link(f"A{source:06d}", f"A{target:06d}", read_with(text, LINK_NAMES), stride, offset)


def test_true_links_hold():
    assert check_link(link(1, 2, "(sum x)"), ALL)
    assert check_link(link(1, 3, "(sub x y)", offset=1), ALL)
    assert check_link(link(1, 4, "x", stride=2), ALL)
    assert check_link(link(1, 7, "(add x 1)"), ALL)


def test_a_claim_that_fails_only_on_hidden_terms_is_refuted_without_a_place():
    assert check_link(link(1, 5, "(sum x)"), ALL) is False


@pytest.mark.parametrize("wrong", [
    link(1, 3, "(sum x)"),  # refuted by shown terms
    link(1, 1, "x"),
    link(1, 2, "(mul n n)"),  # does not use its source
    link(1, 7, "x"),
    link(6, 2, "(sum x)"),  # probe
    link(1, 2, "(sum x)", offset=9),
    link(1, 4, "x", stride=3),
])
def test_what_is_not_checked(wrong):
    with pytest.raises(NotAllowed):
        check_link(wrong, ALL)


def test_no_links_in_an_exam():
    with pytest.raises(Refused):
        Checker([entry(9, lambda n: n, use="tuning-a")], open_verdicts=False).check_link(link(1, 2, "(sum x)"))


def test_derived_terms_end_where_the_source_ends():
    assert len(derive(link(1, 4, "x", stride=2, offset=1), range(20))) == 10


def test_tasks():
    assert pose(Task(read("(mul n n)")))[:4] == (0, 1, 4, 9)
    assert pose(Task(read("(if n (add (a 1) n) (first 0))"), (5,)))[:4] == (5, 6, 8, 11)
    for task in (Task(read("(mod n 2)")), Task(read("(div 1 n)")), Task(read("(mul n n)"), (3,)),
                 Task(read("(if n (add (a 1) n) (first 0))"))):
        with pytest.raises(NotAllowed):
            pose(task)


class Curious:
    """The plain Genesis that also asks for checks and sets itself two tasks."""

    def __init__(self, inner):
        self._inner = inner

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def solve(self, goals, others, ask, tools):
        self.views = [*goals, *others]
        return self._inner.solve(goals, [], ask, tools)

    def claim(self):
        one = self.views[0].id
        program = read_with("(add x 1)", LINK_NAMES)
        return [Link(one, view.id, program) for view in self.views]

    def learn_links(self, held):
        self.held = held

    def invent(self):
        return [Task(read("(mul n n)")), Task(read("(mul n n)")), Task(read("(add n (mul n n))")), Task(
                read("(div 1 n)"))]

    def solve_own(self, views, tools):
        assert all(len(view.terms) == 12 for view in views)
        return [Answer(view.id, read("(mul n n)")) for view in views]

    def learn_own(self, results):
        self.own = [right for _, right in results]


def test_a_session_with_experiments():
    genesis, reverse = (load(half, PLAIN / half, None, 1) for half in ("genesis", "reverse"))
    genesis = Curious(genesis)
    done = session(genesis, reverse, world(60), number=1, budget=3_000_000, goals=20, questions=0)
    assert genesis.own == [True, False]
    assert done.totals["own_tasks"] == 2 and done.totals["own_solved"] == 1
    assert done.totals["checks"] == len(genesis.held)
    assert [m["body"]["solved"] for m in done.board.messages if m["kind"] == "task"] == [True, False]
    plain = session(*(load(half, PLAIN / half, None, 1) for half in ("genesis", "reverse")), world(60), number=1,
                    budget=3_000_000, goals=20, questions=0)
    assert plain.totals["matches"] >= done.totals["matches"]
