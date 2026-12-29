"""P18 The big base of 3 million programs; see `granary`."""

from __future__ import annotations

from . import granary


class Participant(granary.Participant):
    SHORT, MOST = 300_000 * 5, 3_000_000
