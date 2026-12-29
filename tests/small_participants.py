"""Participants of the second queue with a small table, so that a test life is spent on their idea."""

from tournament.participants import (
    advised,
    chooser,
    descent,
    doubter,
    gardener,
    granary,
    granary3,
    handbook,
    kin,
    knower,
    library,
    orchard,
    pruner,
    renewer,
    seeker,
    thinner,
    tutored,
)


class Library(library.Participant):
    SHORT, MOST = 20_000, 60_000


class Descent(descent.Participant):
    TABLE = 60_000


class Chooser(chooser.Participant):
    SHORT, MOST = 20_000, 60_000


class Seeker(seeker.Participant):
    SHORT, MOST, OPEN = 20_000, 60_000, 2


class Thinner(thinner.Participant):
    SHORT, MOST, OPEN = 20_000, 24_000, 2


class Kin(kin.Participant):
    SHORT, MOST = 20_000, 60_000


class Doubter(doubter.Participant):
    SHORT, MOST = 20_000, 60_000


class Granary(granary.Participant):
    SHORT, MOST = 20_000, 60_000


class Granary3(granary3.Participant):
    SHORT, MOST = 30_000, 80_000


class Handbook(handbook.Participant):
    SHORT, MOST = 20_000, 60_000


class Advised(advised.Participant):
    SHORT, MOST = 20_000, 60_000


class Tutored(tutored.Participant):
    SHORT, MOST = 20_000, 60_000


class Renewer(renewer.Participant):
    SHORT, MOST = 20_000, 24_000


class Pruner(pruner.Participant):
    SHORT, MOST = 20_000, 24_000


class Gardener(gardener.Participant):
    SHORT, MOST, OPEN = 20_000, 24_000, 2


class Orchard(orchard.Participant):
    SHORT, MOST, OPEN = 20_000, 24_000, 2


class Knower(knower.Participant):
    SHORT, MOST = 20_000, 60_000
