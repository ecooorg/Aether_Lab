"""Three days alone with planted failures end as the table of Operations says (step 04.1)."""

from datetime import UTC, datetime

from world.session import control
from world.session.control import Outcome, State

BEGIN = datetime(2027, 1, 1, tzinfo=UTC)


def rehearse(planted: dict[int, Outcome], signals: int = 144):
    """One signal every half hour; ``planted`` says how the session of a signal ends when it is not a good one."""
    state, last, done = control.start(BEGIN), Outcome(), []
    for number in range(signals):
        step = control.signal(state, last, BEGIN + number * control.INTERVAL)
        done.append(step)
        if step.action in ("start", "repeat"):
            last = planted.get(number, Outcome())
            state = control.after(state, last)
        elif step.action == "record":
            last = Outcome()
        elif step.action == "stop":
            break
    return state, done


def test_three_good_days_start_every_session():
    state, done = rehearse({})
    assert len(done) == 144 and {step.action for step in done} == {"start"} and state.stopped is None


def test_one_failure_is_repeated_once_and_work_goes_on():
    _, done = rehearse({10: Outcome(finished=False)})
    assert [step.action for step in done[10:13]] == ["start", "repeat", "start"]


def test_a_second_failure_stops():
    state, done = rehearse({10: Outcome(finished=False), 11: Outcome(finished=False)})
    assert done[-1].action == "stop" and len(done) == 13 and "twice" in state.stopped


def test_a_missing_record_is_repeated_before_a_new_session():
    _, done = rehearse({20: Outcome(recorded=(True, False))})
    assert [step.action for step in done[21:23]] == ["record", "start"]


def test_differing_results_and_failed_planted_cases_stop_at_once():
    for outcome in (Outcome(verified=False), Outcome(planted=False)):
        state, done = rehearse({30: outcome})
        assert done[-1].action == "stop" and len(done) == 32 and state.stopped


def test_memory_over_its_share_is_cleaned_first():
    _, done = rehearse({5: Outcome(memory_over=True)})
    assert done[6].clean_first and not done[7].clean_first


def test_nothing_happens_without_the_owner_and_nothing_overlaps():
    assert control.signal(State(), Outcome(), BEGIN).action == "wait"
    assert control.signal(State(alone=True, started=BEGIN, running=True), Outcome(), BEGIN).action == "wait"


def test_a_run_alone_ends_after_seven_days():
    assert control.signal(control.start(BEGIN), Outcome(), BEGIN + control.LONGEST).action == "stop"


def test_the_message_puts_bad_news_first():
    state = State(stopped="the same session failed twice", since_learning=120)
    lines = control.message("2027-01-02", [(True, 40), (False, 0), (False, 0)], state).splitlines()
    assert lines[0].startswith("Stopped") and lines[-1] == "2027-01-02: 1 sessions, 40 matches."
    assert len(lines) == 4
