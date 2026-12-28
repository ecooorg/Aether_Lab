"""C1 A team: the three ideas of round 1 that proved themselves work on one shared memory.

`laws` takes sequences apart, `repair` explains the error of a known program, `archive` collects unlike behaviour. A
program that was right for one becomes at once a starting point for repairs, a stepping stone of the archive and a
known end of the laws. Who works next is chosen by the right answers each brought lately for its time.

Accumulates: what its members accumulate, but from the finds of all. Early sign of failure: the team solves no more than
its members beside each other. Without: the same members, the same turns and the same time, but each learns only from
its own finds. In either arm one exam sheet is made of what all of them found, so the difference is what working
together adds.
"""

from __future__ import annotations

from tournament import lang3
from tournament.workshop import Table, Tasks

from . import archive, laws, repair
from .common import Worker, rows_of


class Laws(laws.Participant):
    """As in round 1, but a sequence taken apart may also end in any program that was right before."""

    ends: Table | None = None

    def note(self, index, rows, less, terms, used, hits, middle=None):
        super().note(index, rows, less, terms, used, hits, middle)
        if self.ends is not None:
            plain, self.table = self.table, self.ends
            super().note(index, rows, less, terms, used, hits, middle)
            self.table = plain

    def learn(self, clock):
        super().learn(clock)
        self.settle()

    def settle(self):
        known = [p for p in sorted(self.right, key=len) if 12 <= len(p) <= 60][:20_000]
        self.ends = Table(known) if known else None


class Relay:
    """The world for members that keep to themselves: what one of them has solved is still marked for the others."""

    def __init__(self, world) -> None:
        self.tasks, self._world, self._truth, self._told = world.tasks, world, {}, {}

    def ask(self, task, place):
        if (task, place) not in self._told:
            self._told[task, place] = self._world.ask(task, place)
        return self._told[task, place]

    def answer(self, task, program):
        if task in self._truth:
            return "right" if lang3.values(program, 15, 50_000) == self._truth[task] else "wrong"
        verdict = self._world.answer(task, program)
        if verdict == "right":
            self._truth[task] = lang3.values(program, 15, 50_000)
        return verdict


class Participant(Worker):
    MEMBERS = {"laws": Laws, "repair": repair.Participant, "archive": archive.Participant}

    def begin(self, world, clock):
        table = Table(lang3.Listing(laws.Participant.TABLE, 10**10))  # one tool for all, in either arm
        kept, self.members = self.stored.get("members", {}), {}
        for name, kind in self.MEMBERS.items():
            made = self.members[name] = kind(None, self.seed)
            made.stored, made.exam, made.shared_table = kept.get(name, {}), self.exam, table
            if self.without:
                made.right, made.belief = made.stored.get("right", {}), made.stored.get("belief", {})
            else:
                made.right, made.belief = self.right, self.belief
            self.prepare(name, made)
            made.begin(world, clock)
        self.members["laws"].settle()
        self.gain = {name: [1.0, 1.0] for name in self.members}  # right answers and seconds, lately
        self.turns = dict.fromkeys(self.members, 0)

    def prepare(self, name, made) -> None:
        """Before a member begins."""

    def exchange(self, member) -> None:
        """After a member's turn."""

    def passed_on(self, programs: list) -> list:
        return programs

    def share_of_exam(self) -> dict[str, float]:
        return dict.fromkeys(self.members, 1.0)

    def turn(self) -> str:
        """The one with the best yield lately; every sixth turn the one that has worked least."""
        if sum(self.turns.values()) % 6 < 1 or min(self.turns.values()) == 0:
            return min(self.gain, key=lambda n: (self.turns[n], n))
        return max(self.gain, key=lambda n: self.gain[n][0] / self.gain[n][1])

    def live(self, world, clock):
        self.exam = False
        world, aside = self.set_aside(world)
        tasks, relay = Tasks([t.terms for t in world.tasks]), Relay(world)
        self.begin(world, clock)
        shared: set[str] = set()
        done = {name: set() if self.without else shared for name in self.members}
        next_time = clock.used + clock.seconds * 0.04
        while clock.left > max(3.0, clock.seconds * 0.03) + clock.seconds * self.MOCK:
            name, start = self.turn(), clock.used
            member = self.members[name]
            hits = member.round(relay, tasks, self.turns[name], clock)
            count = member.harvest(relay, world.tasks, hits, done[name], member.credit)
            self.exchange(member)
            self.turns[name] += 1
            old = self.gain[name]
            self.gain[name] = [0.8 * old[0] + count, 0.8 * old[1] + clock.used - start]
            if not self.without:
                for other in self.members.values():
                    if other is not member:
                        other.fresh += self.passed_on(member.fresh[-count:]) if count else []
            if clock.used > next_time:
                for other in self.members.values():
                    other.learn(clock)
                next_time = clock.used + clock.seconds * 0.08
        for member in self.members.values():
            member.learn(clock)
        self.mock(aside, world, clock, clock.seconds * self.MOCK)

    def solve(self, world, clock):
        self.exam = True
        self.begin(world, clock)
        tasks, rows = Tasks([t.terms for t in world.tasks]), rows_of(world.tasks)
        hits = {name: [] for name in self.members}
        for name, member in self.members.items():
            if member.right:
                hits[name] += member.recall(rows)
        share, used = self.share_of_exam(), dict.fromkeys(self.members, 0.0)
        while clock.left > max(2.0, clock.seconds * 0.1) and sum(map(len, hits.values())) < 400_000:
            name, start = min(used, key=lambda n: used[n] / share[n]), clock.used  # time by share
            hits[name] += self.members[name].round(world, tasks, self.turns[name], clock)
            self.turns[name] += 1
            used[name] += clock.used - start
        return self.sheet(world, world.tasks, [h for made in hits.values() for h in made])

    def ideas(self):
        made = {p: n for m in self.members.values() for p, n in m.right.items()}
        return sorted(made, key=lambda p: (-made[p], len(p)))[:200]

    def keep(self):
        made = {}
        for name, member in self.members.items():
            made[name] = member.keep()
            if self.without:
                right = sorted(member.right.items(), key=lambda kv: (-kv[1], len(kv[0])))[: self.KEEP]
                made[name] |= {"right": dict(right), "belief": member.belief}
        turns = {name: [self.turns[name], round(self.gain[name][1], 1)] for name in self.members}
        return {"members": made, "turns": turns}
