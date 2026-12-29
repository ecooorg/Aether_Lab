"""P20 A handbook of decisions: in this situation do that. Here the decision is which way to search next.

The Owner's idea of 2026-12-29: the agent meets few kinds of decisions, so it can carry what is best in each. `library`
searches in a fixed order: its own right programs, then its table, then drawing at random. Here each next round is
chosen by the situation: the third of the sitting, the way, and how that way did when last tried. This one learns the
handbook from its own lives only (`advised` has it from a teacher, `tutored` starts with the teacher's and learns).
Accumulates: for each situation and way, new rows found and seconds spent. Early sign of failure: the choice settles on
the order `library` already has, or on one way. Without: `library` as it is.
"""

from __future__ import annotations

from tournament.workshop import Table

from . import library

WAYS = ("own", "table", "draw")
EXPLORE, KNOWN = 0.1, 3.0  # share of choices left to chance; seconds after which experience outweighs the teacher


def advice(last: dict[str, str], open_ways: list[str]) -> str:
    """The teacher's rule, written by the assistant before any life: stay with what yields, else go on in this order."""
    for state in ("found", "untried"):
        for way in ("own", "table", "draw"):
            if way in open_ways and last[way] == state:
                return way
    return "table" if "table" in open_ways else "draw"


class Participant(library.Participant):
    TEACHER, LEARNS = False, True

    def __init__(self, memory, seed, without=False, choice="own"):
        super().__init__(memory, seed, without, choice)
        self.book = self.stored.get("book", {})  # "third:way:last" -> [new rows, seconds]

    def begin(self, world, clock):
        super().begin(world, clock)
        self.at = {"own": 0, "table": 0}
        self.last, self.reached = {way: "untried" for way in WAYS}, set()

    def open_ways(self) -> list[str]:
        made = ["own"] if self.known and self.at["own"] < len(self.starts) else []
        if not self.exam or self.at["table"] < self.table.count:
            made.append("table")
        return [*made, "draw"]

    def pick(self, third: int, open_ways: list[str]) -> str:
        cells = {way: self.book.get(f"{third}:{way}:{self.last[way]}", [0, 0.0]) for way in open_ways}
        if self.LEARNS and self.numbers.random() < EXPLORE:
            return open_ways[int(self.numbers.integers(len(open_ways)))]
        if self.TEACHER and (not self.LEARNS or any(spent < KNOWN for _, spent in cells.values())):
            return advice(self.last, open_ways)
        return max(open_ways, key=lambda w: cells[w][0] / cells[w][1] if cells[w][1] else float("inf"))

    def search(self, way: str, tasks, number: int) -> list[tuple]:
        if way == "draw":
            return tasks.draw(self.weights, 40_000_000, self.seeded(number))
        some = self.practice_rows() if not self.exam else range(len(self.rows))
        some = list(some)
        if way == "own":
            values, name, a = self.known.values, self.starts.__getitem__, self.at["own"]
        else:
            values, name, a = self.table.values, self.table.text, self.at["table"]
            if not self.exam:
                a = int(self.numbers.integers(0, max(1, self.table.count - self.BLOCK)))
        self.at[way] += self.BLOCK
        found, _ = self.table.join(self.rows[some], values[a : a + self.BLOCK], per_row=3)
        made = ((some[r], Table.write(name(int(p) + a), int(k), self.table.text(int(q)))) for r, p, k, q in found)
        return [(int(row), text, -1, 1) for row, text in made if len(text) <= 120]

    def round(self, world, tasks, number, clock):
        if self.without:
            return super().round(world, tasks, number, clock)
        if number == 0:
            hits = self.see(0)
            self.reached.update(h[0] for h in hits)
            return hits
        third = min(2, int(3 * clock.used / clock.seconds))
        way = self.pick(third, self.open_ways())
        key, before = f"{third}:{way}:{self.last[way]}", clock.used
        hits = self.search(way, tasks, number)
        new = {h[0] for h in hits} - self.reached
        self.reached |= new
        self.last[way] = "found" if new else "empty"
        if self.LEARNS and not self.exam:
            cell = self.book.setdefault(key, [0, 0.0])
            cell[0] += len(new)
            cell[1] = round(cell[1] + max(1e-3, clock.used - before), 4)
        return hits

    def learn(self, clock):
        super().learn(clock)
        if not self.without:
            self.at = {"own": 0, "table": 0}

    def keep(self):
        return {**super().keep(), "book": self.book}
