"""Theories of the island: what they find, what they ask, and that what is kept comes back whole."""

import random

import pytest

from island import world as w
from island.physics import Laws, Thing
from island.run import make
from island.theory import Record, Theories, records

NAME = "theorist.hard+hunger"


def seen_of(laws, acts):
    from island.ideas import flat_of
    from island.model import describe

    out: dict = {}
    for verb, *things in acts:
        after = laws.apply(verb, *things)[: len(things)]
        out.setdefault(verb, {})[flat_of(things)] = describe(tuple(things), tuple(after))
    return out


def things(dice, count):
    return [Thing(dice.randrange(5), dice.randrange(4), dice.randrange(5)) for _ in range(count)]


def test_what_one_act_shows_about_a_surface_is_known_for_things_never_tried():
    laws, dice = Laws(3), random.Random(1)
    acts = [("wet", thing) for thing in things(dice, 14)] + [("heat", thing) for thing in things(dice, 30)]
    view = Theories().revise(seen_of(laws, acts))
    tried = {(verb, thing) for verb, thing in acts}
    right = total = 0
    for colour in range(5):
        for shape in range(4):
            for surface in range(5):
                thing = Thing(colour, shape, surface)
                if ("wet", thing) in tried:
                    continue
                told = view.outcomes("wet", tuple(thing))
                right += max(told, key=told.get) == laws.apply("wet", thing)[:1]
                total += 1
    assert right / total > 0.95


def test_values_of_another_island_fit_in():
    acts, sizes = records({"wet": {(12, 11, 17): ((frozenset({"same"}),) * 3,)}})
    assert sizes == [13, 12, 18] and isinstance(acts["wet"], Record)
    assert acts["wet"].covered(2, 1 << 17) == 1


def test_a_thing_unlike_all_that_was_tried_is_a_question():
    laws, dice = Laws(3), random.Random(2)
    sticky = laws.nature.index("sticky")
    acts = [("combine", Thing(c, 0, sticky), Thing(c, 1, s)) for c in range(5) for s in range(5)]
    acts += [("combine", *things(dice, 2)) for _ in range(20)]
    acts = [a for a in acts if a[1].surface != sticky or a[1].shape == 0]
    view = Theories().revise(seen_of(laws, acts))
    places = [[0, 1, 2], [3, 4, 5]]
    known = view.unlike("combine", (1, 0, sticky, 1, 1, 2), places)
    new = view.unlike("combine", (1, 3, sticky, 1, 1, 2), places)
    assert known == 0.0 and new > 0


def test_what_is_kept_comes_back_with_the_theories():
    island = w.Island(7)
    agent = make("learner", 7, island, NAME)
    senses = island.senses()
    for _ in range(900):
        senses = island.step(agent.act(senses))
    kept = agent.keep()
    probes = [("strike", *things(random.Random(n), 2)) for n in range(40)]
    before = [agent.model.predict(*probe) for probe in probes]
    rules = [theory.rules for theory in agent.model.theories.held]
    agent.harm(random.Random(1))
    assert [agent.model.predict(*probe) for probe in probes] != before
    agent.restore(kept)
    assert [agent.model.predict(*probe) for probe in probes] == before
    assert [theory.rules for theory in agent.model.theories.held] == rules


def test_who_forgets_at_night_loses_the_theories_too():
    island = w.Island(7)
    agent = make("forgetful", 7, island, NAME)
    senses = island.senses()
    for _ in range(500):
        senses = island.step(agent.act(senses))
    had = agent.model.theories
    agent.day = -1
    agent.act(senses)
    assert agent.model.theories is not had and not agent.model.theories.acts


def test_its_choices_do_not_hang_on_the_run():
    import os
    import subprocess
    import sys

    code = ("from island import world as w\nfrom island.run import make\ni = w.Island(5)\n"
            f"a = make('learner', 5, i, '{NAME}')\ns = i.senses()\n"
            "for _ in range(700): s = i.step(a.act(s))\nprint(s['at'], s['bag'], len(i.found))")
    told = {subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True,
                           env={**os.environ, "PYTHONHASHSEED": seed}).stdout for seed in ("1", "2")}
    assert len(told) == 1


def test_a_night_of_thinking_never_leaves_it_with_a_worse_theory():
    laws, dice = Laws(4), random.Random(5)
    acts = [("strike", *things(dice, 2)) for _ in range(40)] + [("heat", thing) for thing in things(dice, 25)]
    theories = Theories()
    theories.revise(seen_of(laws, acts))
    before = max(theory.score for theory in theories.held)
    theories.begin_anew()
    assert len(theories.held) == 6 and max(theory.score for theory in theories.held) >= before - 12


def test_lives_on_both_kinds_of_island_can_be_asked_for_together():
    from island.trial import placed

    assert placed("learner.none", "near") == ("near", "learner", "none")
    assert placed("far.forgetful.none", "near") == ("far", "forgetful", "none")


def test_theories_given_back_after_a_night_do_not_reuse_a_name():
    laws, dice = Laws(4), random.Random(5)
    acts = [("strike", *things(dice, 2)) for _ in range(40)] + [("heat", thing) for thing in things(dice, 25)]
    theories = Theories()
    theories.revise(seen_of(laws, acts))
    for theory in theories.held:
        theory.names += 1000
        theory.kinds = {name + 1000: kind for name, kind in theory.kinds.items()}
        theory.rules = {act: [(e, {p: n + 1000 for p, n in c.items()}) for e, c in told]
                        for act, told in theory.rules.items()}
    kept = theories.keep()
    theories.begin_anew()
    theories.restore(kept)
    assert all(theory.names >= max(theory.kinds, default=0) for theory in theories.held)


def test_the_switches_on_trial_change_what_they_name():
    from island.theorist import DISPUTED, HALVED, Theorist
    from island.theory import ANEW, CHAINS

    base = {"hard", "hindsight", "hunger"}
    plain, mended = Theorist(3, base), Theorist(3, base | {"check", "dispute", "many"})
    assert (mended.model.theories.chains, mended.model.theories.anew) == (2 * CHAINS, 2 * ANEW)
    assert len(mended.model.theories.held) == 2 * CHAINS and len(plain.model.theories.held) == CHAINS
    laws, dice = Laws(7), random.Random(5)
    mended.model.seen = seen_of(laws, [("strike", *things(dice, 2)) for _ in range(40)])
    asked = [tuple(things(dice, 2)) for _ in range(200)]
    disputed = {pair: mended.model.disputed("strike", pair) for pair in asked}
    assert 0 < sum(disputed.values()) < len(asked)
    for pair, differ in disputed.items():
        worth = mended.open("strike", pair)
        mended.own -= {"dispute"}
        assert worth - mended.open("strike", pair) == pytest.approx(DISPUTED * differ)
        mended.own |= {"dispute"}
    pair = next(pair for pair in asked if disputed[pair])
    target = mended.apply("strike", *pair)[0]
    if target != pair[0]:
        with_check = mended.reckoned(pair, target)
        mended.own -= {"check"}
        assert with_check <= mended.reckoned(pair, target) <= with_check / HALVED**3 + 1e-9


def test_an_unknown_switch_is_still_refused():
    from island.theorist import Theorist

    with pytest.raises(ValueError, match="no such idea"):
        Theorist(3, {"corner"})


def test_the_pathfinder_takes_up_an_act_it_never_met_and_keeps_its_theories():
    from island.finder import EVEN
    from island.physics import VERBS
    from island.theorist import Pathfinder

    agent = Pathfinder(3, {"hard", "hindsight", "hunger", "rested"})
    agent.acts = (*VERBS, "smelt")
    agent.model = agent.fresh()
    assert agent.model.scale["smelt"] == EVEN
    laws, dice = Laws(4), random.Random(5)
    for _ in range(20):
        pair = things(dice, 2)
        agent.note("strike", tuple(pair), tuple(laws.apply("strike", *pair)[:2]))
    for thing in things(dice, 12):  # an act of its own law: what is of shape 1 turns to shape 5
        agent.note("smelt", (thing,), (thing._replace(shape=5) if thing.shape == 1 else thing,))
    assert agent.model.theories.held and "smelt" in agent.model.seen
    kept = agent.keep()
    agent.restore(kept)
    assert len(agent.apply("smelt", things(dice, 1)[0])) == 4 and "smelt" in agent.model.seen


def test_a_pair_that_never_stood_together_in_vain_is_a_question():
    laws, learner = Laws(3), make("learner", 3, w.Island(3), NAME + "+pairs")
    model = learner.model
    one, two, three = Thing(0, 0, 0), Thing(1, 1, 1), Thing(2, 2, 2)
    model.note("combine", (one, two), (one, two))  # nothing came of it: its pairs are heard
    model.note("combine", (two, three), (Thing(2, 1, 3), None))  # something did: its pairs may still hide a law
    assert model.unheard("combine", (one, two)) == 0.0
    assert model.unheard("combine", (two, three)) == 1.0
    assert 0.0 < model.unheard("combine", (one, Thing(1, 2, 2))) < 1.0
    assert model.unheard("heat", (one,)) == 0.0 and laws
