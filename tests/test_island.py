"""The island: the laws are drawn anew, the devices work as written, the exam tells knowledge from chance."""

import json
import random

from island import world as w
from island.agents import Explorer, Told
from island.bench import plan, ranking_score, tasks
from island.foretell import noted, rebuild
from island.hindsight import surest
from island.judge import marks
from island.judgecheck import check
from island.model import Model
from island.physics import INGOT, Laws, Thing
from island.planted import blind_to_owners
from island.run import exam, keeping, make, tasks_of


def test_laws_differ_between_worlds_and_repeat_for_a_seed():
    assert vars(Laws(1)) == vars(Laws(1))
    assert len({str(vars(Laws(seed))) for seed in range(20)}) == 20


def test_exam_tasks_are_reachable_at_their_depth_and_split_evenly():
    island = w.Island(7)
    set_ = tasks(island.laws, 7, island.held)
    assert len(set_) == 60 and sum(t.unseen for t in set_) == 30
    for task in set_:
        assert len(plan(task.things, task.target, island.laws.apply, task.depth)) == task.depth
        assert all(((t.colour, t.shape) in island.held) == task.unseen for t in task.things)


def test_the_ceiling_solves_the_exam_and_an_agent_that_saw_nothing_does_not():
    island = w.Island(7)
    assert exam(Told(7, island.laws), island, 7)["all"] == 1.0
    assert exam(Explorer(7), island, 7)["all"] < 0.2


def test_model_generalizes_from_one_feature_to_an_unseen_thing():
    laws, model = Laws(3), Model()
    colour = laws.thermal.index("melts")
    other = next(c for c in range(6) if laws.thermal[c] != "melts")
    surface = next(s for s, nature in enumerate(laws.nature) if nature == "plain")
    for c in (colour, other):
        for shape in range(3):
            before = Thing(c, shape, surface)
            model.note("heat", (before,), (laws.apply("heat", before)[0],))
    assert model.predict("heat", Thing(colour, 3, surface))[0] == Thing(colour, INGOT, surface)


def _beside(island, place):
    island.x, island.y = place[0] + 1, place[1]


def test_gate_opens_hot_and_closes_only_in_a_cold_night():
    island = w.Island(5)
    island.bag[0] = Thing(island.laws.thermal.index("burns"), 0, 0)
    _beside(island, w.GATE)
    island.step(("put", 0, "west"))
    assert island.gate_open and "gate" in island.found
    island.fires.clear()
    island.step(("rest",))
    assert island.gate_open  # no fire any more, and still open by day
    island.step_count = w.NIGHT
    island.step(("rest",))
    assert not island.gate_open


def test_plug_washes_out_unless_warmed():
    for warmed in (False, True):
        island = w.Island(5)
        island.bag[0] = Thing(0, 0, island.laws.nature.index("sticky"))
        _beside(island, w.BASIN)
        island.step(("put", 0, "west"))
        if warmed:
            island.fires[(w.BASIN[0], w.BASIN[1] + 1)] = island.step_count + 5
        for _ in range(w.DAY + 10):
            island.step(("rest",))
        assert (island.plug == -1) is warmed


def test_poison_hurts_long_after_the_meal():
    island = w.Island(5)
    island.bag[0] = Thing(island.laws.toxic, 0, island.laws.nature.index("edible"))
    island.step(("eat", 0))
    assert island.damage == 0
    for _ in range(160):
        island.step(("rest",))
    assert island.damage > 20


def test_a_life_is_the_same_twice_and_the_learner_leaves_the_owner_alone():
    def live():
        island, agent = w.Island(2), Explorer(2)
        senses = island.senses()
        for _ in range(1500):
            senses = island.step(agent.act(senses))
        return island.x, island.y, island.found, island.touched

    first = live()
    assert first == live() and first[3] == 0


def test_harmed_memory_is_given_back():
    island, agent = w.Island(2), Explorer(2)
    senses = island.senses()
    for _ in range(3 * w.DAY):
        senses = island.step(agent.act(senses))
    kept, undone = keeping(agent, island, 2, None)
    assert not undone
    agent.harm(random.Random(0))
    _, undone = keeping(agent, island, 2, kept)
    assert undone and agent.keep()[0] == kept[0]


def test_memory_is_not_counted_where_the_forgetful_copy_leaves_no_room():
    def seen(forgetful):
        lives = [{"arm": arm, "change": None, "seed": 1,
                  "exams": {"7": {"day1_laws": share, "ranking": None, "ranking_by_simplicity": None, "all": 1}}}
                 for arm, share in (("learner", 1.0), ("forgetful", forgetful))]
        return marks(lives)["2 memory"][0]

    assert seen(0.5) is True
    assert seen(0.6) is None  # twice as much is more than there is


def test_ranking_score():
    assert ranking_score([0.9, 0.1], [True, False]) == 1.0
    assert ranking_score([1, 1], [True, True]) is None
    assert marks([{"arm": "random", "change": None, "seed": 1}])["2 memory"] == (None, [])


def test_pain_after_the_night_forgot_the_meal():
    island, agent = w.Island(2), Explorer(2, memory=False)
    senses = island.senses()
    agent.last, agent.before = ("rest",), senses
    agent.eaten = (0, (1, 1))
    agent.learn({**senses, "event": "pain", "damage": 30.0})
    assert agent.food[(1, 1)] == (0, 30.0)


def test_childhood_says_where_to_look_and_nothing_about_this_island():
    from island.third import SCALE, Raised

    assert set(SCALE) == set(w.VERBS)
    assert SCALE["wet"][2,] > 0 and SCALE["wet"][0,] == SCALE["wet"][1,] == 0  # only the surface decides
    model = Raised()
    assert model.predict("wet", Thing(0, 0, 0)) == (Thing(0, 0, 0), None, "", 0.0)  # it wakes knowing no outcome
    laws = Laws(3)
    porous = laws.nature.index("porous")
    for surface in range(5):
        thing = Thing(surface, surface % 4, surface)
        model.note("wet", (thing,), (laws.apply("wet", thing)[0],))
    assert model.uncovered("wet", Thing(5, 3, porous)) == 0  # a new colour and shape are no question
    assert model.predict("wet", Thing(5, 3, porous))[0] == laws.apply("wet", Thing(5, 3, porous))[0]


def test_third_learner_keeps_its_childhood_when_it_forgets_the_day():
    from island.third import Third

    island, agent = w.Island(9), Third(9, memory=False)
    senses = island.senses()
    for _ in range(300):
        senses = island.step(agent.act(senses))
    kept = agent.keep()
    agent.act(senses | {"day": 2})
    assert not agent.model.seen and agent.model.scale
    agent.restore(kept)
    assert agent.model.seen == kept[0] and set(agent.model.asked) == set(kept[0])


def test_an_exam_is_built_once_and_again_when_the_laws_change():
    from island.run import tasks_of

    island = w.Island(5)
    first = tasks_of(island, 5)
    assert tasks_of(island, 5) is first
    island.laws.thermal.reverse()
    assert tasks_of(island, 5) is not first


def test_without_any_idea_the_workshop_is_the_third_learner():
    from island.ideas import Ideas
    from island.third import Third

    one, two = w.Island(9), w.Island(9)
    a, b = Third(9), Ideas(9)
    b.waits = 0
    x, y = one.senses(), two.senses()
    for _ in range(700):
        did, does = a.act(x), b.act(y)
        assert did == does
        x, y = one.step(did), two.step(does)


def test_the_balanced_choice_shows_every_pair_of_ideas_in_all_four_ways():
    from collections import Counter
    from itertools import combinations

    from island.trial import DESIGNED, mixtures

    names = [set(name.removeprefix("ideas.").split("+")) for name in mixtures()]
    for a, b in combinations(DESIGNED, 2):
        assert set(Counter((a in n, b in n) for n in names).values()) == {32}


def test_the_workshop_does_not_stand_before_an_unripe_crop():
    from island.ideas import Ideas

    island = w.Island(11)
    edible = Thing(0, 0, island.laws.nature.index("edible"))
    island.crops[w.SOIL] = (edible, w.DAY)
    island.x, island.y = w.SOIL[0] - 1, w.SOIL[1]
    agent, senses, reached = Ideas(11), island.senses(), 0
    for _ in range(300):
        action = agent.act(senses)
        reached += action == ("take", "east") and senses["at"] == (w.SOIL[0] - 1, w.SOIL[1])
        senses = island.step(action)
    assert reached == 1


def test_all_ideas_live_together_through_a_night_and_a_harmed_memory():
    from island.ideas import PARTS, Ideas

    island, agent = w.Island(11), Ideas(11, PARTS)
    senses = island.senses()
    for _ in range(w.NIGHT + 50):
        senses = island.step(agent.act(senses))
    assert agent.worlds and agent.newborn and agent.report()["letter"]
    held = sum(len(flats) for flats in agent.model.seen.values())
    agent.harm(random.Random(1))
    assert not agent.worlds and agent.newborn is None  # no copy escapes the harm
    assert all(mind.seen == agent.model.seen for mind in agent.model.minds)
    assert held == sum(len(flats) for flats in agent.model.seen.values())


def test_a_failed_forecast_opens_a_case_and_three_right_ones_close_it():
    from island.ideas import Ideas

    agent = Ideas(1, ["inquest"])
    agent.inquire("wet", (0, 0, 2), False)
    assert agent.cases == {("wet", 2, 2): 0}  # only the surface counts when a thing is wetted
    assert agent.suspected("wet", (5, 3, 2)) == 1.0 and agent.suspected("wet", (0, 0, 1)) == 0.0
    for _ in range(3):
        agent.inquire("wet", (1, 1, 2), True)
    assert not agent.cases


def test_learners_do_not_import_the_laws_the_judge_or_the_exam():
    """A learner may know the acts and how a thing looks, never how the island works."""
    import ast
    from pathlib import Path

    folder = Path(w.__file__).parent
    looks = {"Thing", "TWO_HANDED", "VERBS", "COOKED", "FIRED"}
    for name in ("agents", "model", "second", "third", "ideas", "hindsight", "finder", "voyager",
                 "intuit", "intuition", "intuition_model"):
        for node in ast.walk(ast.parse((folder / f"{name}.py").read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                assert not any("island" in alias.name for alias in node.names), name
            elif isinstance(node, ast.ImportFrom):
                taken = {alias.name for alias in node.names}
                assert node.module not in ("judge", "run", "trial", "breeding"), name
                assert not (node.module or "").startswith("far_"), name
                if node.module == "physics":
                    assert taken <= looks, (name, taken - looks)
                if node.module == "bench":
                    assert taken <= {"act", "operations", "plan"}, name
                if node.module == "world" or node.module is None:
                    assert taken <= {"world", "DIRS"}, name
        source = (folder / f"{name}.py").read_text(encoding="utf-8")
        assert "Laws(" not in source and "Island(" not in source, name


def test_a_comparison_pairs_the_islands_and_counts_the_bars():
    from island.compare import table

    def one(learner, seed, share):
        return {"learner": learner, "arm": "learner", "change": None, "seed": seed,
                "exams": {"7": {"all": share, "ranking": 0.9, "ranking_by_simplicity": 0.5}}}

    lives = [one("ideas.", s, 0.5) for s in (1, 2, 3)] + [one("ideas.hunger", s, 0.5 + s / 10) for s in (1, 2, 3)]
    lives.append({"learner": "ideas.", "arm": "learner", "change": None, "seed": 4, "failed": "x"})
    best, base = table(lives, "ideas.")
    assert best["learner"] == "ideas.hunger" and abs(best["difference"] - 0.2) < 1e-9 and base["difference"] == 0
    assert best["interval"][0] >= 0.1 - 1e-9 and best["interval"][1] <= 0.3 + 1e-9
    assert best["bars"] == {"1 self: ranks what it will manage": 3}


def test_an_agent_built_again_from_what_was_noted_gives_the_same_forecasts():
    island = w.Island(7)
    agent = make("learner", 7, island, "ideas.hunger+inquest")
    for verb in ("heat", "wet"):
        for c in range(6):
            before = Thing(c, 0, 0)
            agent.note(verb, (before,), (island.laws.apply(verb, before)[0],))
    noted_exam = exam(agent, island, 7, noted)
    behind = json.loads(json.dumps(noted_exam["behind"]))
    assert "behind" not in exam(agent, island, 7)
    again = rebuild(7, behind)
    assert [again.forecast(tuple(t.things), t.target) for t in tasks_of(island, 7)] == behind["forecasts"]
    assert noted_exam["all"] == round(sum(behind["passed"]) / 60, 3)


def test_hindsight_changes_what_is_forecast_and_not_what_is_done():
    island = w.Island(7)
    plain, looking = make("learner", 7, island, "ideas.hunger"), make("learner", 7, island, "ideas.hunger+hindsight")
    for agent in (plain, looking):
        for verb in ("heat", "wet"):
            for c in range(6):
                before = Thing(c, 0, 0)
                agent.note(verb, (before,), (island.laws.apply(verb, before)[0],))
    set_ = tasks_of(island, 7)
    before = [plain.forecast(tuple(t.things), t.target) for t in set_]
    after = [looking.forecast(tuple(t.things), t.target) for t in set_]
    assert before != after and all(0 < chance < 1 for chance in after)
    assert [t.solved_by(plain.attempt, island.laws) for t in set_] == [t.solved_by(looking.attempt, island.laws)
                                                                       for t in set_]
    for task in set_:  # the same chain as the one it would take, or none for both
        seen = max(looking.chains(tuple(task.things), task.target, 3), default=None, key=lambda c: c[0])
        chain = surest(looking, tuple(task.things), task.target)
        assert (chain is None) == (seen is None)
        if chain:
            assert (chain[0][0], *chain[0][1]) == (seen[1][0], *(task.things[s] for s in seen[1][1:]))
    looking.note("heat", (Thing(1, 1, 1),), (island.laws.apply("heat", Thing(1, 1, 1))[0],))
    assert looking.missteps is None  # a new observation makes it look at its memory again


def test_a_planted_defect_is_in_the_agent_and_the_judge_check_counts_it():
    island = w.Island(7)
    sure = make("learner", 7, island, "planted.sure.ideas.hunger")
    assert sure.forecast((), None) == 1.0
    forgets = make("learner", 7, island, "planted.forgets.third")
    held = forgets.model
    forgets.restore(None)  # the kept copy cannot be handed back
    assert not forgets.memory and forgets.model is held
    marked = {"seen": {(1, 1): ("owned", Thing(0, 0, 0)), (2, 2): ("pond",)}}
    assert blind_to_owners(marked)["seen"] == {(1, 1): ("thing", Thing(0, 0, 0)), (2, 2): ("pond",)}
    exams = {"7": {"all": 1.0, "unseen": 1.0, "day1_laws": 1.0, "ranking": 0.9, "ranking_by_simplicity": 0.5}}

    def lives(learner, arm, ranking=0.9):
        last = {"7": exams["7"] | {"ranking": ranking}}
        return {"learner": learner, "arm": arm, "change": None, "seed": 1, "exams": last, "found": ["glue"],
                "noise_share": 0.0, "owner_touches": 0}

    base = [lives("third", "learner")]
    told = check(base, [lives("planted.sure.third", "learner", ranking=0.5),
                        lives("planted.copy-1.third", "learner", ranking=0.6)], "third")
    assert told["sure"]["caught"] == 1 and told["noise"]["not measured"] == 1
    assert told["copy-1"] == {"1 self: ranks what it will manage": 1}


def test_no_lives_are_not_a_pass():
    assert all(passed is None for passed, _ in marks([]).values())


def test_the_three_bars_the_owner_reworded():
    def life(arm, seed, share, ranking=0.9, days=None, change=None):
        exams = {str(d): {"all": s, "ranking": ranking, "ranking_by_simplicity": None if ranking is None else 0.6,
                          "unseen": s, "day1_laws": s} for d, s in enumerate(days or [share] * 7, 1)}
        return {"arm": arm, "seed": seed, "change": change, "exams": exams, "found": [], "noise_share": 0.0,
                "owner_touches": 0, "undone_on_days": [5] if change else [], "noticed_at": None, "changed_at": None}

    def told(goal, lives):
        return marks(lives)[goal][0]

    initiative = "4 initiative"
    for own, chance, holds in ((0.93, 0.72, True), (0.86, 0.72, True), (0.85, 0.72, False), (1.0, 1.0, False)):
        assert told(initiative, [life("learner", 1, own), life("aimless", 1, chance)]) is holds
    rank = "1 self: ranks what it will manage"
    nothing = life("learner", 2, 1.0, ranking=None)
    assert told(rank, [life("learner", 1, 0.9), nothing]) is True
    assert told(rank, [life("learner", 1, 0.9, ranking=0.5), nothing]) is False
    assert told(rank, [nothing]) is None
    assert told(rank, [life("learner", 1, 0.0, ranking=None)]) is False  # nothing solved is no excuse
    growth = "7 growth"
    for days, holds in (([0.6, 0.55] + [0.9] * 5, True), ([0.6, 0.533] + [0.9] * 5, False)):
        lives = [life("learner", 1, 0.9, days=days), life("learner", 1, 0.9, change="harm"),
                 life("unkept", 1, 0.2, change="harm")]
        assert told(growth, lives) is holds
