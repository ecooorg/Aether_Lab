"""The first learner judged on the far island: the finder with these switches, frozen on 30.12.2026.

`--learners voyager`. The switches are fixed here so that the judged name cannot mean anything else later; the code it
runs on is the commit of the judged series.
"""

from .finder import Finder

SWITCHES = ("hard", "hunger", "hindsight", "rested", "unstuck", "recheck", "revise", "stirred", "out")


class Voyager(Finder):
    def __init__(self, seed: int, **kinds):
        super().__init__(seed, SWITCHES, **kinds)
