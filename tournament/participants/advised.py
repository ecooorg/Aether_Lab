"""P19 The handbook from a teacher, the assistant's rule alone; see `handbook`."""

from __future__ import annotations

from . import handbook


class Participant(handbook.Participant):
    TEACHER, LEARNS = True, False
