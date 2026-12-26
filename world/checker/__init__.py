"""The judge. It alone holds hidden terms, runs every program itself and counts questions and answers."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from world.language import Failure, Program, ProgramError, engine, read, reference
from world.pack.load import EXTRA, SHOWN, Entry
from world.session import experiments


class Refused(ValueError):
    """The request breaks a rule of the world."""


@dataclass(frozen=True)
class Verdict:
    verdict: str  # match, refuted or failed
    first_wrong: int | None = None
    reason: str | None = None


def judge(program: Program, terms: tuple[int, ...], pieces: Mapping[str, Program] | None = None) -> Verdict:
    """Compares a program with all known terms. A match is confirmed by the second interpreter."""
    made = engine.evaluate(program, len(terms), terms, dict(pieces or {}))
    place = made.first_wrong(terms)
    if place is None:
        again = reference.evaluate(program, len(terms), terms, dict(pieces or {}))
        if again.first_wrong(terms) is not None:
            raise RuntimeError("the two interpreters disagree; no verdict can be trusted")
        return Verdict("match")
    value = made.values[place]
    return Verdict("failed", place, value.reason) if isinstance(value, Failure) else Verdict("refuted", place)


class Checker:
    """One run of the judge over a fixed set of sequences.

    ``open_verdicts`` is for practice only. Otherwise an answer gets no reply, and only ``totals`` tells how it went.
    """

    def __init__(self, entries: Iterable[Entry], *, open_verdicts: bool) -> None:
        self._entries = {entry.id: entry for entry in entries}
        if open_verdicts and any(entry.use not in ("practice", "probe") for entry in self._entries.values()):
            raise Refused("open verdicts are for practice sequences only")
        self._open = open_verdicts
        self._asked: dict[str, set[int]] = {}
        self._answered: dict[str, Verdict] = {}
        self.count: Counter[str] = Counter()

    def shown(self) -> dict[str, tuple[int, ...]]:
        """What the agent may see at once."""
        return {name: entry.terms[:SHOWN] for name, entry in self._entries.items()}

    def families(self) -> dict[str, str]:
        return {name: entry.family for name, entry in self._entries.items()}

    def _entry(self, sequence: str) -> Entry:
        if sequence not in self._entries:
            raise Refused(f"{sequence} is not part of this run")
        return self._entries[sequence]

    def ask(self, sequence: str, position: int) -> int:
        """One further term. Each of the ``EXTRA`` positions after the shown ones can be asked for once."""
        entry = self._entry(sequence)
        asked = self._asked.setdefault(sequence, set())
        if isinstance(position, bool) or position not in range(SHOWN, SHOWN + EXTRA):
            raise Refused(f"position {position} cannot be asked for")
        if position in asked:
            raise Refused(f"position {position} of {sequence} was asked for before")
        if sequence in self._answered:
            raise Refused(f"{sequence} was answered already")
        asked.add(position)
        self.count["questions"] += 1
        return entry.terms[position]

    def answer(self, sequence: str, program: str, pieces: Mapping[str, Program] | None = None) -> Verdict | None:
        """The verdict on practice sequences, otherwise nothing. One answer per sequence and run."""
        entry = self._entry(sequence)
        if sequence in self._answered:
            raise Refused(f"{sequence} was answered already")
        try:
            verdict = judge(read(program), entry.terms, pieces)
        except ProgramError as error:
            raise Refused(f"not a program: {error}") from error
        self._answered[sequence] = verdict
        self.count["answers"] += 1
        self.count[verdict.verdict] += 1
        return verdict if self._open else None

    def check_link(self, link: experiments.Link) -> bool:
        """Whether a claimed link holds; for practice only."""
        if not self._open:
            raise Refused("links are checked in practice only")
        return experiments.check_link(link, self._entries)

    def totals(self) -> dict[str, int]:
        names = ("answers", "match", "refuted", "failed", "questions")
        return {"sequences": len(self._entries), **{name: self.count[name] for name in names}}
