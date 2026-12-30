"""The island with causes that act days later: the pit, the shelf, the exam part and the bar."""

import pytest

from island import late_judge
from island import world as w
from island.bench import operations
from island.far_exam import far_tasks
from island.far_laws import FarLaws
from island.ideas import LETGO, OLD, flat_of, steady_fit
from island.late_exam import LATE_TASKS, late_tasks
from island.late_laws import RIPE, LateLaws, Thing
from island.late_run import LateGuesser, LateTold, life, make
from island.late_world import LAG, PIT, SHELF, LateIsland
from island.third import SCALE, fit


def test_every_season_ripens_its_surfaces_each_into_another_and_the_far_laws_stay():
    laws, far = LateLaws(5), FarLaws(5)
    assert (laws.thermal, laws.nature, laws.smelts, laws.tans) == (far.thermal, far.nature, far.smelts, far.tans)
    for surfaces in laws.surfaces:
        assert sorted(laws.ripens[s] for s in surfaces) == list(RIPE)


def test_what_is_buried_comes_up_two_days_later_and_waits_through_a_season():
    island = LateIsland(5)
    island.x, island.y = PIT[0] - 1, PIT[1]
    island.things.pop((island.x, island.y), None)
    thing = Thing(island.laws.colours[0][0], island.laws.shapes[0][0], island.laws.surfaces[0][0])
    island.bag[0] = thing
    assert ("ripen", "away") in island.senses()["offers"]
    island.step(("put", 0, "east"))
    assert island.bag[0] is None and SHELF not in island.things
    island.step_count += LAG - 2
    island.step(("rest",))
    assert island.things[SHELF] == thing._replace(surface=island.laws.ripens[thing.surface])
    island.step_count = 4 * w.DAY - 1
    island.step(("rest",))
    assert island.season == 2 and island.things[SHELF].surface in RIPE


def test_the_late_part_has_no_way_without_the_pit_and_the_told_agent_passes_it():
    tasks = late_tasks(601)
    assert len(tasks) == LATE_TASKS
    island = LateIsland(601)
    told, guesser = LateTold(601, island.laws), LateGuesser(601, island.laws)
    laws = island.laws.after_the_turn()
    assert all(t.solved_by(told.attempt, laws) for t in tasks)
    for task in tasks:
        if task.depth == 1:  # four things look like the source of the target: naming the act is not enough
            assert sum(t[:2] == task.target[:2] for t in task.things) >= 4
    assert sum(t.solved_by(guesser.attempt, laws) for t in tasks) < 0.75 * LATE_TASKS
    assert not any(t.solved_by(lambda things, *_, t=t: next(operations(things)), laws) for t in tasks if t.depth == 3)


def test_the_far_exam_is_not_changed_by_the_new_island():
    before = [(t.things, t.target) for t in far_tasks(302)]
    late_tasks(302)
    assert before == [(t.things, t.target) for t in far_tasks(302)]


def test_the_told_agent_buries_and_fetches_in_a_week():
    out = life("told", 601)
    assert {"bury", "ripen"} <= set(out["found"]) and out["exams"][7]["late"] == 1.0


def test_a_learner_that_knows_nothing_of_the_pit_lives_there_unchanged():
    island = LateIsland(5)
    agent = make("learner", 5, island, "voyager")
    senses = island.senses()
    for _ in range(400):
        senses = island.step(agent.act(senses))
    assert island.step_count == 400


def lives(arm, late, found=("ripen",)):
    return [{"island": "late", "arm": arm, "seed": seed, "change": None, "learner": "x", "found": list(found),
             "exams": {"7": {"late": late}}} for seed in late_judge.SEEDS]


def test_the_bar_of_late_causes_can_fail():
    assert late_judge.marks(lives("learner", 0.8) + lives("forgetful", 0.2))["bar"]["holds"]
    for learner, forgetful in ((0.6, 0.1), (0.8, 0.5)):
        assert not late_judge.marks(lives("learner", learner) + lives("forgetful", forgetful))["bar"]["holds"]
    assert not late_judge.marks(lives("learner", 0.8, ()) + lives("forgetful", 0.2))["bar"]["holds"]
    with pytest.raises(ValueError):
        late_judge.marks(lives("learner", 0.8)[1:] + lives("forgetful", 0.2))


def test_the_diary_pairs_what_comes_up_with_what_it_buried():
    agent = make("learner", 5, LateIsland(5), "finder.diary")
    thing = Thing(1, 2, 3)
    agent.sent = [(Thing(4, 4, 4), "ripen", 0), (thing, "ripen", 0)]
    agent.acts = (*agent.acts, "ripen")
    agent.model.scale = {**agent.model.scale, "ripen": {(0,): 1.0, (1,): 1.0, (2,): 1.0}}
    agent.scale = {**agent.scale, "ripen": {(0,): 1.0, (1,): 1.0, (2,): 1.0}}
    agent.recall(Thing(9, 9, 9), (1, 1), 100)  # unlike everything it gave: not its own
    assert len(agent.sent) == 2
    agent.recall(thing._replace(surface=RIPE[0]), (1, 1), 100)
    assert [t for t, *_ in agent.sent] == [Thing(4, 4, 4)] and agent.yields == {(1, 1): 100}


def test_a_surface_that_twice_gave_nothing_is_not_tasted_again():
    agent, plain = make("learner", 5, LateIsland(5), "finder.barren"), make("learner", 5, LateIsland(5), "finder.diary")
    for each in (agent, plain):
        each.food = {(1, 7): (0, 5), (2, 7): (0, 5), (1, 8): (0, 5), (2, 9): (25, 0), (3, 9): (0, 5)}
    assert not agent.worth_tasting(Thing(3, 0, 7)) and plain.worth_tasting(Thing(3, 0, 7))
    assert agent.worth_tasting(Thing(3, 0, 8)) and agent.worth_tasting(Thing(4, 0, 9))


def test_the_far_islands_can_house_the_agent_of_chance_goals_and_the_one_that_copies():
    island = LateIsland(3)
    assert make("aimless", 3, island, "keeper").goals == "chance"
    assert make("rote", 3, island, "keeper").rote
    own = make("learner", 3, island, "keeper")
    assert own.goals == "own" and not own.rote


def test_what_was_put_down_to_make_room_is_left_lying_for_a_while():
    agent, plain = make("learner", 5, LateIsland(5), "finder.letgo"), make("learner", 5, LateIsland(5), "finder.diary")
    for one in (agent, plain):
        one.dropped["thing"], one.now = 100, 110
    assert not agent.wanted_again("thing") and plain.wanted_again("thing")
    assert agent.wanted_again("other")
    agent.now = 100 + LETGO
    assert agent.wanted_again("thing")


def test_a_contradiction_makes_earlier_answers_old_only_with_doubt():
    for switches, doubted in (("finder.revise+stirred+doubt", True), ("finder.revise+stirred", False)):
        agent = make("learner", 5, LateIsland(5), switches)
        old, was, now = (Thing(0, 0, 0),), (Thing(0, 0, 1),), (Thing(0, 0, 2),)
        agent.note("heat", old, was)
        agent.now = 50
        agent.note("heat", old, now)
        assert (agent.stirred_at == 50) is doubted


def test_an_answer_grows_old_after_a_day_only_with_aged():
    for switches, old in (("finder.recheck+stirred+aged", True), ("finder.recheck+stirred", False)):
        agent = make("learner", 5, LateIsland(5), switches)
        agent.answered_at["asked"], agent.now = 1, 2 + OLD
        assert agent.outdated("asked") is old


def test_nothing_happening_contradicts_an_older_change_only_with_silence():
    for switches, dropped in (("finder.revise+silence", True), ("finder.revise", False)):
        agent = make("learner", 5, LateIsland(5), switches)
        first, second = (Thing(0, 0, 0),), (Thing(0, 1, 0),)
        agent.note("heat", first, (Thing(0, 0, 1),))
        agent.note("heat", second, second)
        assert (flat_of(first) not in agent.model.seen["heat"]) is dropped


def test_a_contradiction_makes_old_the_answers_about_the_same_act_only_with_kin():
    for switches, old in (("finder.recheck+revise+kin", True), ("finder.recheck+revise", False)):
        agent = make("learner", 5, LateIsland(5), switches)
        thing, was, now = (Thing(0, 0, 0),), (Thing(0, 0, 1),), (Thing(0, 0, 2),)
        agent.answered_at = {("heat", "other"): 1, ("wet", "other"): 1}
        agent.note("heat", thing, was)
        agent.now = 50
        agent.note("heat", thing, now)
        assert agent.outdated(("heat", "other")) is old and not agent.outdated(("wet", "other"))


def test_one_odd_case_costs_no_older_record_with_twice():
    for switches, kept in (("finder.revise+twice", True), ("finder.revise", False)):
        agent = make("learner", 5, LateIsland(5), switches)
        first, second, third = (Thing(0, 0, 0),), (Thing(0, 1, 0),), (Thing(0, 2, 0),)
        agent.note("heat", first, (Thing(0, 0, 1),))
        agent.note("heat", second, (Thing(0, 1, 2),))
        assert (flat_of(first) in agent.model.seen["heat"]) is kept
        agent.note("heat", third, (Thing(0, 2, 2),))
        assert flat_of(first) not in agent.model.seen["heat"]


def test_what_is_seen_after_a_contradiction_is_held_as_young_only_with_young():
    for switches, held in (("finder.revise+young", True), ("finder.revise", False)):
        agent = make("learner", 5, LateIsland(5), switches)
        thing, was = (Thing(0, 0, 0),), (Thing(0, 0, 1),)
        agent.note("heat", thing, was)
        assert not agent.model.young
        agent.note("heat", (Thing(0, 1, 0),), (Thing(0, 1, 2),))
        assert (("heat", flat_of((Thing(0, 1, 0),))) in agent.model.young) is held


def test_the_steady_laws_are_those_of_the_third_learner_until_switched():
    agent = make("learner", 5, LateIsland(5), "finder.even")
    for old, new in (((0, 0, 0), (0, 0, 1)), ((0, 1, 0), (0, 1, 0)), ((1, 0, 0), (1, 0, 1))):
        agent.note("heat", (Thing(*old),), (Thing(*new),))
    assert agent.model.even and not agent.model.calm
    samples, scale = list(agent.model.seen["heat"].items()), SCALE["heat"]
    plain = fit(samples, scale)
    assert steady_fit(samples, scale, False, False) == plain
    for even, calm in ((True, False), (False, True)):
        effects, weights = steady_fit(samples, scale, even, calm)
        assert effects == plain[0] and set(weights) == set(plain[1]) and weights != plain[1]


def test_a_chorus_of_part_memories_only_lowers_what_it_says_of_a_chain():
    plain, sung = (make("learner", 5, LateIsland(5), s) for s in ("finder.hindsight", "finder.hindsight+chorus"))
    for agent in (plain, sung):
        for old, new in (((0, 0, 0), (0, 0, 1)), ((0, 1, 0), (0, 1, 1)), ((1, 0, 0), (1, 0, 1))):
            agent.note("heat", (Thing(*old),), (Thing(*new),))
    things, target = (Thing(2, 0, 0), Thing(0, 0, 0)), Thing(2, 0, 1)
    dreams = sung.dreams.getstate()
    assert 0 <= sung.forecast(things, target) <= plain.forecast(things, target)
    assert sung.dreams.getstate() == dreams


def test_the_tuner_changes_how_laws_are_drawn_only_when_another_way_foretells_more():
    agent = make("learner", 5, LateIsland(5), "finder.tuner")
    for colour in range(3):
        for shape in range(3):
            for surface in range(2):
                old = Thing(colour, shape, surface)
                agent.note("heat", (old,), (Thing(colour, shape, 1),))
    scores = {way: agent.foretold("heat", list(agent.model.seen["heat"].items()), way)
              for way in ((False, False), (True, False), (False, True))}
    agent.tune()
    chosen = agent.model.manner.get("heat", (False, False))
    assert scores[chosen] == max(scores.values())
    assert chosen == (False, False) or scores[chosen] > scores[False, False]
    agent._hold(agent.model.seen, agent.model.met)
    assert agent.model.manner.get("heat", (False, False)) == chosen
