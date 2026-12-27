import pytest

from world.compare.weekly import Candidate, forecast_score, text, verdict, weekly

CANDIDATES = [
    Candidate("finding", "a rule solves (a 1) rows", "journal/cmp-0001", 0.9),
    Candidate("question", "which family next", "journal/cmp-0002", 0.2),
    Candidate("request", "more steps", "journal/cmp-0003", 0.1),
]


def test_one_chosen_and_one_control_without_a_visible_mark():
    both = weekly(CANDIDATES, seed=3)
    assert sorted(mark for _, mark in both) == ["chosen", "control"]
    chosen = next(t for t, mark in both if mark == "chosen")
    assert chosen.startswith("I found something") and "cmp-0001" in chosen
    assert all("chosen" not in t and "control" not in t for t, _ in both)
    assert weekly(CANDIDATES[:1], seed=3) == []


def test_free_text_is_refused():
    with pytest.raises(ValueError):
        text(Candidate("finding", "see <script>", "journal/cmp-0001", 1.0))
    with pytest.raises(ValueError):
        text(Candidate("praise", "well done", "journal/cmp-0001", 1.0))


def test_verdict_needs_six_weeks_and_beats_the_control():
    assert verdict([(True, False)] * 5) is None
    assert verdict([(True, False)] * 4 + [(False, False)] * 2)
    assert not verdict([(True, True)] * 6)


def test_forecasts_of_winning_against_the_usual_share():
    good = [(0.9, True), (0.1, False)] * 5
    error, usual = forecast_score(good)
    assert error < usual
    error, usual = forecast_score([(1 - chance, won) for chance, won in good])
    assert error > usual
    assert forecast_score([]) is None
