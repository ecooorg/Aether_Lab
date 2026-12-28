"""Participants of the second queue with a small table, so that a test life is spent on their idea and not on the table."""

from tournament.participants import descent, double, library, neighbours, rewrite


class Library(library.Participant):
    SHORT, MOST = 20_000, 60_000


class Descent(descent.Participant):
    TABLE = 60_000


class Double(double.Participant):
    TABLE = 60_000


class Neighbours(neighbours.Participant):
    pass


class Rewrite(rewrite.Participant):
    pass
