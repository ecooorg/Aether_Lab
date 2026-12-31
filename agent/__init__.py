"""The home of the Aether agent: which generation it is and what it is made of (`passport.json`).

The judge, the worlds and their laws are not part of it and stay in `island/`.
"""

import json
from pathlib import Path

HOME = Path(__file__).parent
NAME = "aether"


def passport() -> dict:
    return json.loads((HOME / "passport.json").read_text(encoding="utf-8"))


def resolve(learner: str) -> str:
    """`aether` stands for the switches the passport names now; any other name is left as it is. Lives are recorded
    under the switches, so that a record keeps its meaning after the agent is replaced."""
    return passport()["learner"] if learner == NAME else learner
