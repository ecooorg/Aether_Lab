"""Control: lists all short programs, answers with the shortest that fits. It has no memory and cannot grow."""

from __future__ import annotations

from tournament import lang3

from . import Base


def ask_and_choose(world, task, programs: list[str]) -> str | None:
    """Asks where the programs differ, then keeps the shortest that is still right; shared by several participants."""
    ahead = {p: lang3.values(p, 15, 50_000)[12:] for p in programs}
    ahead = {p: v for p, v in ahead.items() if None not in v}
    for place in (14, 13, 12):
        if not ahead:
            return None
        term = world.ask(task.id, place)
        if term is not None:
            ahead = {p: v for p, v in ahead.items() if v[place - 12] == term}
    return min(ahead, key=lambda p: (len(p), p), default=None)


class Participant(Base):
    MOST = 2_500_000

    def solve(self, world, clock):
        table = lang3.Listing(self.MOST, int(60_000_000 * clock.left))
        found = table.look([task.terms for task in world.tasks], keep=6)
        made = {}
        for task, entries in zip(world.tasks, found, strict=True):
            if clock.left < 1:
                break
            if entries and (best := ask_and_choose(world, task, [table.text(e) for e in entries])):
                made[task.id] = (best, True)
        return made
