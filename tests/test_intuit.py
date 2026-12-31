"""The switch `intuit` without numpy and torch: the network's answer is stood in for."""

import pytest

from island import ideas, intuit, run

LEARNER = "ideas.barren+hard+hunger+out+intuit"


def test_the_switch_asks_for_its_weights(monkeypatch):
    monkeypatch.delenv(intuit.PATH, raising=False)
    with pytest.raises(ValueError, match=intuit.PATH):
        run.raised_by(LEARNER)(1)


def test_acts_never_tried_are_told_by_the_network_from_all_that_is_remembered(monkeypatch):
    monkeypatch.setenv(intuit.PATH, "nowhere")
    given, asked = [], []

    def prepared(context):
        given.append(context)
        return ()

    def shares(held, verb, flat):
        asked.append((verb, flat))
        return [], [1.0]

    monkeypatch.setattr(ideas, "intuition_context", prepared)
    monkeypatch.setattr(ideas, "intuition_shares", shares)
    life = run.life("learner", 1, days=2, day_steps=1500, learner=LEARNER)
    assert asked and given and life["exams"][2]["all"] is not None
    assert {verb for context in given for verb, _, _ in context} - {"strike"}, "all verbs are read together"
    assert all(len(set((v, f) for v, f, _ in c)) == len(c) for c in given), "each act once"


def test_the_breeder_never_gives_it_out():
    from island.ideas import PARTS

    assert "intuit" not in PARTS
