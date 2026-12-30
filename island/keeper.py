"""The first learner judged on the island of late causes: `voyager` with the switch `diary`, frozen on 30.12.2026.

`--learners keeper`. The switches are fixed here so that the judged name cannot mean anything else later; the code it
runs on is the commit of the judged series.
"""

from .finder import Finder
from .voyager import SWITCHES as VOYAGER

SWITCHES = (*VOYAGER, "diary")


class Keeper(Finder):
    def __init__(self, seed: int, **kinds):
        super().__init__(seed, SWITCHES, **kinds)
