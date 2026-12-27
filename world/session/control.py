"""Decides what happens at a start signal when the agent runs alone (step 04.1). Nothing calls it on a schedule.

The rules are the table of docs/OPERATIONS.md in ecooorg/Aether, section 4. The module only decides: it starts, writes
and sends nothing. ``alone`` is False until the Owner presses Start.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import datetime, timedelta

INTERVAL = timedelta(minutes=30)  # of the start signal
LONGEST = timedelta(days=7)  # of one run alone
STALE = 100  # sessions without learning before it is reported


@dataclass(frozen=True)
class State:
    alone: bool = False
    started: datetime | None = None
    running: bool = False
    failures: int = 0  # of the same session, one after another
    stopped: str | None = None  # why; only a new start of the Owner clears it
    since_learning: int = 0


@dataclass(frozen=True)
class Outcome:
    """What is known of the last session."""

    finished: bool = True
    verified: bool = True
    planted: bool = True  # the planted cases passed
    recorded: tuple[bool, bool] = (True, True)  # in the journals of genesis and reverse
    learned: bool = True
    memory_over: bool = False


@dataclass(frozen=True)
class Step:
    action: str  # wait, start, repeat (same seed), record (the missing half), stop
    reason: str
    clean_first: bool = False


def start(now: datetime) -> State:
    """The Owner's button."""
    return State(alone=True, started=now)


def after(state: State, outcome: Outcome) -> State:
    """The state once a session has ended."""
    stopped = state.stopped
    if not outcome.planted:
        stopped = "the planted cases fail: results since the last pass are doubtful"
    elif not outcome.verified:
        stopped = "verified results differ from the claimed ones: find the cause first"
    failures = 0 if outcome.finished else state.failures + 1
    if failures >= 2 and stopped is None:
        stopped = "the same session failed twice"
    since = 0 if outcome.learned else state.since_learning + outcome.finished
    return replace(state, running=False, failures=failures, stopped=stopped, since_learning=since)


def signal(state: State, last: Outcome, now: datetime) -> Step:
    """What to do at a start signal."""
    if not state.alone:
        return Step("wait", "not started by the Owner")
    if state.stopped:
        return Step("stop", state.stopped)
    if state.started is None or now - state.started >= LONGEST:
        return Step("stop", "the seven days are over")
    if state.running:
        return Step("wait", "a session is running")
    if state.failures:
        return Step("repeat", "the last session failed; memory is unchanged")
    if last.recorded[0] != last.recorded[1]:
        return Step("record", "one half lacks the record of the last session")
    return Step("start", "due", clean_first=last.memory_over)


def message(day: str, sessions: Sequence[tuple[bool, int]], state: State) -> str:
    """The daily message: ``sessions`` of the day as (finished, matches). Bad news comes first."""
    failed = sum(not finished for finished, _ in sessions)
    lines = []
    if state.stopped:
        lines.append(f"Stopped: {state.stopped}.")
    if failed:
        lines.append(f"{failed} sessions failed.")
    if state.since_learning >= STALE:
        lines.append(f"No learning for {state.since_learning} sessions: check the share of sequences never tried.")
    matches = sum(found for finished, found in sessions if finished)
    lines.append(f"{day}: {len(sessions) - failed} sessions, {matches} matches.")
    return "\n".join(lines)
