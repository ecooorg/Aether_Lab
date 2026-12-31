"""The rule of the generations: what counts as held, as worse and as better, and what the program proposes."""

from island import generation as g


def islands(passed: int, total: int = 32, start: int = 0) -> dict:
    return {seed: start <= seed < start + passed for seed in range(total)}


def test_a_mark_is_held_on_nine_islands_in_ten():
    assert g.holds(islands(29)) is True
    assert g.holds(islands(28)) is False
    assert g.holds(islands(20, total=23)) is None


def test_one_island_either_way_is_chance():
    base, new = {"m": islands(20)}, {"m": islands(21)}
    out = g.verdict(base, new)
    assert not out["better"] and not out["worse"] and not out["replaces"]


def test_a_clear_gain_replaces_and_a_clear_loss_forbids_it():
    base = {"a": islands(20), "b": islands(30)}
    assert g.verdict(base, {"a": islands(29), "b": islands(30)})["replaces"]
    out = g.verdict(base, {"a": islands(29), "b": islands(22)})
    assert out["better"] == ["a"] and out["worse"] == ["b"] and not out["replaces"]


def test_a_mark_the_new_one_does_not_measure_forbids_replacing():
    base = {"a": islands(20), "b": islands(30)}
    out = g.verdict(base, {"a": islands(31), "b": {}})
    assert out["missing"] == ["b"] and not out["replaces"]


def test_the_program_proposes_one_part_more_or_less_and_nothing_twice():
    base = "ideas.hard+hunger"
    made = g.proposals(base, [], 5, 1)
    assert len(made) == 5 and len(set(made)) == 5
    assert all(len(g.parts_of(name) ^ g.parts_of(base)) == 1 for name in made)
    assert not set(made) & set(g.proposals(base, made, 5, 2))
    assert not any(set(g.HARMFUL) & g.parts_of(name) for name in made)
