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
