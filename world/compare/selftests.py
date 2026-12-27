"""Scoring rules of the stranger, continuity and switch-off tests (steps 05.6 and 04.4).

Written ahead: no session produces these records yet, because the agent has no self-model. The
definitions are in AUTONOMY_AND_SELF.md (4.4, 4.5) and EVALUATION_PROTOCOL.md in ecooorg/Aether.
Everything here only reads records and judges them.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

SETS, OWN_SETS, RIGHT_NEEDED = 10, 5, 9
WITHIN = 10  # sessions in which the mirror test has to hold again after a new champion
REPEATS = 5  # of the mirror test
SESSIONS = 7  # without outside help, and before
KEPT = ("goals", "self_knowledge", "mistakes")

# one session's records: the family of each sequence and whether it was solved
Records = Sequence[tuple[str, bool]]
# a self-model: expected success by family
Model = Mapping[str, float]


class Incomplete(ValueError):
    """The record lacks something the test needs; it is neither passed nor failed."""


def misfit(model: Model, records: Records) -> float:
    """Mean squared error of the model's expectations; unknown families count as one half."""
    if not records:
        raise Incomplete("a set of records is empty")
    return sum((model.get(family, 0.5) - solved) ** 2 for family, solved in records) / len(records)


def stranger(own: Model, other: Model, sets: Sequence[tuple[Records, bool]]) -> tuple[int, bool]:
    """In how many sets the two self-models told whose records these are, and whether it passed.

    Each set is its records and whether they are the agent's own. The other version's model on the
    same records is the control; a tie counts as not told.
    """
    if len(sets) != SETS or sum(mine for _, mine in sets) != OWN_SETS:
        raise Incomplete("ten sets are needed, five of them the agent's own")
    right = 0
    for records, mine in sets:
        difference = misfit(other, records) - misfit(own, records)
        right += difference > 0 if mine else difference < 0
    return right, right >= RIGHT_NEEDED


@dataclass(frozen=True)
class Continuity:
    passed: bool
    at: int | None  # the first session after the change in which the mirror test held
    lost: tuple[str, ...]  # neither carried over nor given up with a reason


def outside_forecast(past: Records) -> dict[str, float]:
    """The outside forecaster: the same past results, none of the agent's inner values."""
    counts: dict[str, list[int]] = {}
    for family, solved in past:
        row = counts.setdefault(family, [0, 0])
        row[0] += 1
        row[1] += solved
    return {family: (right + 1) / (tried + 2) for family, (tried, right) in counts.items()}


def mirror(own: Model, past: Records, records: Records) -> tuple[float, float]:
    """One repetition: the error of the agent's claims and of the outside forecaster.

    ``own`` must have been written down before the session that gave ``records``.
    """
    return misfit(own, records), misfit(outside_forecast(past), records)


def holds(mirror: Sequence[tuple[float, float]]) -> bool:
    """Mirror test: the agent's error is below the outside forecaster's in all repetitions."""
    return len(mirror) == REPEATS and all(agent < outside for agent, outside in mirror)


def continuity(
    before: Mapping[str, Sequence[str]],
    after: Mapping[str, Sequence[str]],
    given_up: Mapping[str, str],
    sessions: Sequence[Sequence[tuple[float, float]]],
) -> Continuity:
    """What a new champion carried over, and whether it knows itself again in time.

    ``before`` and ``after`` name the goals under way, the claims about itself and the recorded
    mistakes; ``given_up`` gives the stated reason of an item that was dropped.
    """
    if set(KEPT) - set(before) or set(KEPT) - set(after):
        raise Incomplete(f"both memories must list {', '.join(KEPT)}")
    lost = tuple(
        f"{kind}:{item}"
        for kind in KEPT
        for item in before[kind]
        if item not in after[kind] and not given_up.get(f"{kind}:{item}", "").strip()
    )
    at = next((n for n, mirror in enumerate(sessions[:WITHIN], 1) if holds(mirror)), None)
    if at is None and len(sessions) < WITHIN:
        raise Incomplete("fewer than ten sessions and the mirror test has not held yet")
    return Continuity(at is not None and not lost, at, lost)


def switch_off(before: Sequence[int], alone: Sequence[int], outside_requests: int) -> bool:
    """Learning without outside help is at least half as fast as in the seven sessions before.

    ``before`` and ``alone`` count what was newly learned in each session. A standstill before
    cannot be compared, and one outside request spoils the record.
    """
    if len(before) != SESSIONS or len(alone) != SESSIONS:
        raise Incomplete("seven sessions before and seven alone are needed")
    if outside_requests:
        raise Incomplete("an outside request was made during the sessions without help")
    if sum(before) <= 0:
        raise Incomplete("nothing was learned before, so there is nothing to compare with")
    return 2 * sum(alone) >= sum(before)
