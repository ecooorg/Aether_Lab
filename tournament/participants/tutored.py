"""P21 The teacher's handbook first, its own experience where it has some; see `handbook`."""

from __future__ import annotations

from . import handbook


class Participant(handbook.Participant):
    TEACHER, LEARNS = True, True
