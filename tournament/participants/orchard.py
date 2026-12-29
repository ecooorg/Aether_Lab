"""P11 Pruning at the full size: `gardener` with the limit of `library`, the limit the relay agent works with.

Pruning counted at half the limit. Whether it also lifts the agent above the full-size library shows only in a life long
enough to fill it. Accumulates: what `seeker` accumulates. Early sign of failure: the longer life ends where the full
library ends. Without: `seeker` with the full limit, which stops when full.
"""

from __future__ import annotations

from . import gardener, library


class Participant(gardener.Participant):
    MOST = library.Participant.MOST
