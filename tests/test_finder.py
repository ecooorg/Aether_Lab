"""The finder: what it does with places and offered acts, and the switch `rested`."""

from island import world as w
from island.far_laws import Thing
from island.far_world import BOG, FarIsland
from island.finder import Finder
from island.ideas import Ideas
from island.physics import VERBS


def test_a_spent_agent_rests_until_it_has_recovered():
    island = w.Island(11)
    senses = island.senses()
    plain, rested = Ideas(11), Ideas(11, ["rested"])
    for agent in (plain, rested):
        agent.choose(senses | {"strength": 14})
    again = senses | {"strength": 20}  # back on its feet, but not recovered
    assert rested.choose(again) == ("rest",) and plain.choose(again) != ("rest",)
    assert rested.choose(senses | {"strength": 60}) != ("rest",) and not rested.spent


def test_the_finder_takes_an_offered_act_into_what_it_chains():
    agent, island = Finder(302), FarIsland(302)
    island.x, island.y = BOG[0] + 1, BOG[1]
    island.things.pop((island.x, island.y), None)
    senses = island.senses()
    assert agent.acts == VERBS and senses["offers"] == (("steep", "left"),)
    agent.act(senses)
    assert agent.acts == (*VERBS, "steep") and "steep" in agent.model.scale
    assert "steep" not in Finder(302).model.scale  # and the numbers of its childhood are not written into


def test_what_it_left_and_took_back_is_remembered_as_that_act():
    agent, island = Finder(302), FarIsland(302)
    island.x, island.y = BOG[0] + 1, BOG[1]
    island.things.pop((island.x, island.y), None)
    colour = next(c for c in island.laws.colours[0] if island.laws.tans[c])
    old = Thing(colour, island.laws.shapes[0][0], island.laws.surfaces[0][0])
    island.bag[0] = old
    senses = island.senses()
    agent.act(senses)  # learns that the place works on what is left there
    agent.last, agent.before = ("put", 0, "west"), senses
    senses = island.step(("put", 0, "west"))
    agent.learn(senses)
    assert agent.left and agent.left[0][1] == old
    island.step_count += 2 * w.DAY // 2
    agent.last, agent.before = ("take", "west"), island.senses()
    senses = island.step(("take", "west"))
    agent.learn(senses)
    assert not agent.left and agent.model.tried("steep", old)
    assert agent.apply("steep", old)[0] == island.laws.apply("steep", old)[0]


def test_an_agent_that_paces_between_two_cells_breaks_off():
    agent, senses = Ideas(11, ["unstuck"]), w.Island(11).senses()
    for step in range(60):
        agent.trail.append((8, 8 + step % 2))
    assert agent.pacing(senses) and agent.aside and not agent.trail
    plain = Ideas(11, ["unstuck"])
    plain.trail.extend((x % 14, 1) for x in range(60))  # a long walk is no pacing
    assert not plain.pacing(senses)


def test_the_finder_goes_back_to_the_place_not_to_where_it_stood():
    agent, island = Finder(302), FarIsland(302)
    island.x, island.y = BOG[0] + 1, BOG[1]
    island.things.pop((island.x, island.y), None)
    agent.act(island.senses())
    assert agent.spots["steep"] == (BOG, "left")


def test_a_new_change_drops_the_old_one_it_refutes_on_what_counts():
    agent = Ideas(11, ["revise"])
    old, other = (Thing(1, 0, 0),), (Thing(2, 0, 0),)
    agent.note("heat", old, (Thing(1, 0, 4),))
    agent.note("heat", other, (Thing(2, 0, 4),))
    same_colour = (Thing(1, 1, 0),)
    agent.note("heat", same_colour, (None,))  # this colour burns now
    assert not agent.model.tried("heat", *old) and agent.model.tried("heat", *other)
    agent.note("heat", (Thing(2, 1, 0),), (Thing(2, 1, 0),))  # nothing happening refutes nothing
    assert agent.model.tried("heat", *other)


def test_the_finder_lives_with_inquest_when_an_offered_act_surprises_it():
    agent, island = Finder(302, ["inquest"]), FarIsland(302)
    island.x, island.y = BOG[0] + 1, BOG[1]
    island.things.pop((island.x, island.y), None)
    agent.act(island.senses())
    agent.note("steep", (Thing(1, 0, 0),), (Thing(1, 0, 4),))
    assert agent.suspected("steep", (1, 0, 0)) >= 0


def test_what_was_answered_long_ago_is_worth_asking_again():
    agent, plain = Ideas(11, ["recheck"]), Ideas(11)
    bag = (Thing(1, 1, 0), None, None, None)
    for one in (agent, plain):
        one.note("heat", (Thing(1, 0, 0),), (Thing(1, 0, 4),))
    before = agent.novelty(("heat", 0), bag)
    agent.now = plain.now = 3 * w.DAY  # a day and more later
    agent._worth, plain._worth = {}, {}
    now = agent.novelty(("heat", 0), bag)
    assert now > before and now > plain.novelty(("heat", 0), bag)


def test_an_answer_is_outdated_once_the_world_showed_something_new():
    agent, senses = Ideas(11, ["recheck", "stirred"]), w.Island(11).senses()
    agent.note("heat", (Thing(1, 0, 0),), (Thing(1, 0, 4),))
    asked = next(iter(agent.answered_at))
    ground = {(5, 5): ("thing", Thing(1, 0, 4))}  # what it made itself is nothing new
    later = senses | {"day": 3, "step": 5000, "seen": ground}
    agent.look(later)
    agent.look(later)
    assert not agent.outdated(asked)
    foreign = later | {"seen": {(5, 6): ("thing", Thing(3, 2, 1))}}
    agent.look(foreign)
    assert not agent.outdated(asked)  # seen once: it may be noise
    agent.look(foreign)
    assert agent.outdated(asked)


def test_cases_asked_for_are_kept_with_a_life():
    from island.trial import _life

    life_ = _life(("learner", 1, None, "ideas.hard", True, 1, "near"))
    assert life_["exams"][1]["behind"]["forecasts"]


def test_walled_in_by_loose_things_it_takes_one_and_leaves():
    takes = []

    def furthest(parts):
        agent, island = Ideas(11, parts), w.Island(11)
        ring = [(x, y) for x in range(2, 7) for y in range(5, 10) if x in (2, 6) or y in (5, 9)]
        things = list(island.things.values())
        island.things = {(x, y): thing for (x, y), thing in island.things.items() if not (2 <= x <= 6 and 5 <= y <= 9)}
        island.things |= {cell: things[i % len(things)] for i, cell in enumerate(ring)}
        island.x, island.y, island.bag = 4, 7, things[:4]
        senses, out, took = island.senses(), 0, 0
        for _ in range(300):
            action = agent.act(senses)
            took += action[0] == "take"
            senses = island.step(action)
            out = max(out, max(abs(island.x - 4), abs(island.y - 7)))
        takes.append(took)
        return out

    assert furthest(["out"]) > 2
    assert takes[0] < 20  # not the same gap opened and filled over and over


def test_it_does_not_wall_itself_in_at_home():
    agent, island = Ideas(11, ["out"]), w.Island(11)
    x, y = w.SHELTER
    things = list(island.things.values())
    island.things = {(a, b): thing for (a, b), thing in island.things.items() if abs(a - x) + abs(b - y) > 3}
    island.things |= {(x - 1, y): things[0], (x + 1, y): things[1], (x, y - 1): things[2]}
    island.x, island.y, island.bag = x, y, things[3:7]
    agent.look(island.senses())
    assert agent.keeping_a_way(island.senses(), ("put", 0, "south"))[0] == "move"  # the only way out stays open

    island.things[x, y + 1], island.bag = things[3], [*things[4:7], None]
    agent.look(island.senses())
    assert agent.way_out(island.senses())[0] == "take"  # walled in on its own doorstep: it takes one away


def test_walled_in_with_full_hands_it_eats_one_to_take_one():
    agent, island = Ideas(11, ["out"]), w.Island(11)
    x, y = w.SHELTER
    things = list(island.things.values())
    island.things = {(a, b): thing for (a, b), thing in island.things.items() if abs(a - x) + abs(b - y) > 3}
    island.things |= {(x - 1, y): things[0], (x + 1, y): things[1], (x, y - 1): things[2], (x, y + 1): things[3]}
    island.x, island.y, island.bag = x, y, things[4:8]
    agent.look(island.senses())
    first = agent.way_out(island.senses())
    assert first[0] == "eat"
    agent.look(island.step(first))
    assert agent.way_out(island.senses())[0] == "take"
