"""P18 The big base of 5 million programs; see `granary`."""

from __future__ import annotations

from . import granary


class Participant(granary.Participant):
    SHORT, MOST = 500_000 * 5, 5_000_000
