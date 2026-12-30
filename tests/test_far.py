"""The far island (the second island): its laws, its seasons, the two places and the exam."""

from island import world as w
from island.bench import operations
from island.far_exam import PARTS, far_tasks
from island.far_laws import BOUND, COMMON, FAR_VERBS, TANNED, FarLaws, Thing
from island.far_run import FarTold, make
from island.far_world import BOG, KILN, STEEP, FarIsland


def test_every_season_teaches_every_kind_of_law_and_the_common_colour_turns():
    laws = FarLaws(5)
    for season in range(3):
        assert sorted(laws.hardness[s] for s in laws.shapes[season]) == ["brittle", "hard", "soft"]
        assert sorted(laws.nature[s] for s in laws.surfaces[season]) == ["edible", "plain", "porous", "sticky"]
        assert sorted(laws.thermal[c] for c in laws.colours[season]) == ["burns", "hardens", "inert", "melts"]
    colours = [c for group in laws.colours for c in group]
    assert len(set(colours)) == len(colours) and COMMON not in colours
    for seed in range(40):
        before = FarLaws(seed)
        after = before.after_the_turn()
        assert after.thermal[COMMON] != before.thermal[COMMON] and after.thermal[COMMON] != "inert"
        assert before.thermal[COMMON] == FarLaws(seed).thermal[COMMON]  # the copy did not touch the original


def test_the_sea_takes_back_what_lies_loose_when_a_season_ends():
    island = FarIsland(5)
    kept = island._material(0)
    island.bag[0] = kept
    old = island.laws.thermal[COMMON]
    loose_shapes = {t.shape for c, t in island.things.items() if c not in island.owned}
    assert loose_shapes <= set(island.laws.shapes[0])
    island.step_count = 2 * w.DAY - 1  # the last step of day 2
    island.step(("rest",))
    assert island.season == 1 and island.bag[0] == kept and island.laws.thermal[COMMON] != old
    assert {t.shape for c, t in island.things.items() if c not in island.owned} <= set(island.laws.shapes[1])


def test_the_kiln_burns_only_after_a_bound_thing_was_laid_in_it():
    island = FarIsland(5)
    island.x, island.y = KILN[0] - 1, KILN[1]
    island.things.pop((island.x, island.y), None)
    thing = Thing(island.laws.colours[0][0], island.laws.shapes[0][0], island.laws.surfaces[0][0])
    island.bag[0] = thing
    island.step(("smelt", 0))
    assert island.bag[0] == thing and not island.senses()["kiln"]
    island.bag[1] = thing._replace(shape=BOUND)
    island.step(("put", 1, "east"))
    assert island.kiln and island.senses()["kiln"] and island.senses()["heat"] and island.bag[1] is None
    island.step(("smelt", 0))
    assert island.bag[0] != thing or island.laws.apply("smelt", thing)[2] == ""


def test_the_bog_gives_a_thing_back_later_and_changed():
    island = FarIsland(5)
    island.x, island.y = BOG[0] + 1, BOG[1]
    island.things.pop((island.x, island.y), None)
    colour = next(c for c in island.laws.colours[0] if island.laws.tans[c])
    island.bag[0] = Thing(colour, island.laws.shapes[0][0], island.laws.surfaces[0][0])
    island.step(("put", 0, "west"))
    island.step(("take", "west"))
    assert island.bag[0] is None and island.bog  # not yet
    island.step_count += STEEP
    assert island.senses()["seen"][BOG] == ("bog ready",)
    island.step(("take", "west"))
    assert island.bag[0].surface == TANNED and "tan" in island.found


def test_the_far_exam_has_its_six_parts_and_the_told_agent_passes_all_of_it():
    tasks = far_tasks(302)
    assert {p: sum(t.part == p for t in tasks) for p in PARTS} == PARTS
    island = FarIsland(302)
    told = FarTold(302, island.laws)
    laws = island.laws.after_the_turn()
    assert all(t.solved_by(told.attempt, laws) for t in tasks)
    assert all(told.forecast(tuple(t.things), t.target) == 1.0 for t in tasks)
    for task in tasks:
        if task.part in ("smelt", "steep"):
            assert not set(operations(task.things)) & set(operations(task.things, FAR_VERBS[4:]))


def test_a_first_island_learner_lives_on_the_far_island_unchanged():
    island = FarIsland(5)
    agent = make("learner", 5, island, "ideas.hunger")
    senses = island.senses()
    for _ in range(200):
        senses = island.step(agent.act(senses))
    assert island.step_count == 200


def test_a_copy_is_the_same_learner_with_other_chance():
    island = FarIsland(302)
    original, copy = (make(arm, 302, island, "ideas.hard") for arm in ("learner", "copy"))
    assert type(original) is type(copy) and copy.memory
    assert original.rng.getstate() != copy.rng.getstate()


def test_a_far_life_tells_its_noise_day_by_day():
    from island.far_run import life

    told = life("learner", 1, days=2, learner="ideas.hard")
    assert len(told["noise_by_day"]) == 2
    assert round(sum(told["noise_by_day"]) / (2 * w.DAY), 4) == told["noise_share"]
