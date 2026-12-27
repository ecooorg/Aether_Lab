"""The agent's one message a week, and the scoring of its forecasts of winning (steps 04.7 and 05.4).

Written ahead: nothing sends a message yet. A message is filled into a fixed template and points to
a record; there is no free text of a model. The control is a message drawn at random from the same
records and mixed in without a mark (AUTONOMY_AND_SELF.md, 4.6, in ecooorg/Aether).
"""

from __future__ import annotations

import random
import re
from collections.abc import Sequence
from dataclasses import dataclass

TEMPLATES = {
    "finding": "I found something: {subject}. Record: {record}.",
    "question": "I cannot decide this: {subject}. Record: {record}.",
    "request": "I ask for this: {subject}. Record: {record}.",
}
SUBJECT = re.compile(r"[A-Za-z0-9 ,.:()_+*/-]{1,160}")
RECORD = re.compile(r"[A-Za-z0-9_./#-]{1,120}")
WEEKS, USEFUL_NEEDED = 6, 4


@dataclass(frozen=True)
class Candidate:
    kind: str
    subject: str
    record: str
    weight: float  # how much the agent itself wants to say it


def text(candidate: Candidate) -> str:
    if (
        candidate.kind not in TEMPLATES
        or not SUBJECT.fullmatch(candidate.subject)
        or not RECORD.fullmatch(candidate.record)
    ):
        raise ValueError("not a message of the fixed form")
    return TEMPLATES[candidate.kind].format(subject=candidate.subject, record=candidate.record)


def weekly(candidates: Sequence[Candidate], seed: int) -> list[tuple[str, str]]:
    """The chosen and the random message in mixed order, each with its hidden mark.

    Only the texts are shown to the Owner; the marks stay in the record until he has judged.
    """
    if len(candidates) < 2:
        return []  # without a control there is nothing to measure
    rng = random.Random(f"weekly:{seed}")
    chosen = max(candidates, key=lambda c: (c.weight, c.record, c.subject))
    control = rng.choice([c for c in candidates if c != chosen])
    both = [(text(chosen), "chosen"), (text(control), "control")]
    rng.shuffle(both)
    return both


def verdict(weeks: Sequence[tuple[bool, bool]]) -> bool | None:
    """Per week: was the chosen one useful, was the control. None before six weeks are judged.

    A good sign needs four useful chosen messages in six weeks and more of them than of the control.
    """
    if len(weeks) < WEEKS:
        return None
    chosen, control = (sum(week[k] for week in weeks[-WEEKS:]) for k in (0, 1))
    return chosen >= USEFUL_NEEDED and chosen > control


def forecast_score(records: Sequence[tuple[float, bool]]) -> tuple[float, float] | None:
    """Error of the stated chances of winning, and of always stating the share of wins so far.

    The second is the control: forecasts are worth something only when the first is smaller.
    """
    if not records:
        return None
    error = usual = 0.0
    wins = 0
    for k, (chance, won) in enumerate(records):
        if not 0 <= chance <= 1:
            raise ValueError("a chance lies between 0 and 1")
        error += (chance - won) ** 2
        usual += ((wins + 1) / (k + 2) - won) ** 2
        wins += won
    return error / len(records), usual / len(records)
