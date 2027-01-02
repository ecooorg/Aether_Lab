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


def life(learner, arm, seed, change=None, share=0.5, island=None, **more):
    exam = {"all": share, "unseen": share, "ranking": None, "ranking_by_simplicity": None, "day1_laws": share,
            "A": share, "B": share, "C": share}
    made = {"learner": learner, "arm": arm, "seed": seed, "change": change, "found": [], "noise_share": 0.0,
            "owner_touches": 0, "noticed_at": None, "changed_at": None, "undone_on_days": [],
            "exams": {str(day): dict(exam) for day in range(1, 8)}, **more}
    return made | ({"island": island} if island else {})


def test_memory_is_read_from_the_far_islands_alone():
    lives = [life("a", arm, seed, island=island, share=share) for seed in (1, 2, 3) for island, arm, share in (
        (None, "learner", 0.9), (None, "forgetful", 0.9), ("far", "learner", 0.9 if seed < 3 else 0.6),
        ("far", "forgetful", 0.3))]
    assert g.table(lives, "a")[g.MEMORY] == {1: True, 2: True, 3: False}
    near = [r for r in lives if not r.get("island")]
    assert g.table(near, "a")[g.MEMORY] == {}
    unmeasured = [life("a", "learner", 1, island="far", share=0.9), life("a", "forgetful", 1, island="far", share=0.6)]
    assert g.table(unmeasured, "a")[g.MEMORY] == {}


def test_memory_left_unmeasured_forbids_replacing_even_if_the_base_did_not_measure_it():
    out = g.verdict({"a": islands(20), g.MEMORY: {}}, {"a": islands(31), g.MEMORY: {}})
    assert out["better"] == ["a"] and out["missing"] == [g.MEMORY] and not out["replaces"]


def test_a_small_gain_on_most_islands_is_seen_in_the_shares_and_not_in_the_marks():
    marks = {"a": islands(25), g.MEMORY: islands(30)}
    before = {"exam": {seed: 0.8 + 0.01 * (seed % 5) for seed in range(32)}}
    after = {"exam": {seed: share + (0.06 if seed % 4 else -0.03) for seed, share in before["exam"].items()}}
    out = g.verdict(marks, marks, before, after)
    assert out["better"] == ["exam"] and out["replaces"]
    back = g.verdict(marks, marks, after, before)
    assert back["worse"] == ["exam"] and not back["replaces"]
    assert not g.verdict(marks, marks, before, before)["replaces"]
    assert g.verdict(marks, marks, before, {"exam": {}})["missing"] == ["exam"]


def test_the_shares_are_of_the_learners_own_lives_on_the_right_island_and_day():
    lives = [life("a", "learner", 1, share=0.7), life("a", "aimless", 1, share=0.1),
             life("a", "learner", 1, change="rule", share=0.6), life("a", "learner", 1, change="harm", share=0.2),
             life("a", "learner", 9, island="far", share=0.8), life("b", "learner", 1, share=1.0)]
    told = g.shares(lives, "a")
    assert told["exam, day 7"] == {1: 0.7} and told["after a changed law, day 5"] == {1: 0.6}
    assert {seed: round(share, 3) for seed, share in told["three seasons, far island"].items()} == {9: 0.8}


def test_equal_learners_are_rarely_told_apart():
    import random
    dice = random.Random(3)
    told = [g.by_signs([dice.gauss(0, 0.1) for _ in range(40)]) < 0.05 for _ in range(40)]
    assert sum(told) <= 6


def test_initiative_is_read_from_the_far_island_where_it_was_lived_there():
    near = [life("a", "learner", 1, share=1.0), life("a", "aimless", 1, share=1.0)]
    assert g.table(near, "a")[g.INITIATIVE] == {1: False}  # as in the generations before the eleventh
    shares = {1: (0.9, 0.7), 2: (0.9, 0.85), 3: (1.0, 1.0)}
    far = [life("a", arm, seed, island="far", share=share) for seed, pair in shares.items()
           for arm, share in zip(("learner", "aimless"), pair, strict=True)]
    # a copy without errors leaves none to halve, and its island is left out
    assert g.table([*near, *far], "a")[g.INITIATIVE] == {1: True, 2: False}
    far[0]["owner_touches"] = 1
    assert g.table([*near, *far], "a")[g.INITIATIVE] == {1: False, 2: False}


def test_the_forecast_of_itself_is_read_from_the_last_exam_with_an_error():
    mark = "1 self: ranks what it will manage"
    one = life("a", "learner", 1)
    for day, (share, order) in enumerate(((0.9, 0.5), (0.9, 0.8), (0.9, 0.9), (1.0, None), (1.0, None)), 1):
        one["exams"][str(day)] |= {"all": share, "ranking": order, "ranking_by_simplicity": 0.5}
    for day in ("6", "7"):
        one["exams"][day]["all"] = 1.0
    assert g.table([one], "a")[mark] == {1: True}  # day 3, not day 1 nor the best
    one["exams"]["5"] |= {"all": 0.98, "ranking": 0.6}
    assert g.table([one], "a")[mark] == {1: False}  # the bar is the same
    for exam in one["exams"].values():
        exam["all"] = 1.0
    assert g.table([one], "a")[mark] == {}


def test_bog_and_kiln_of_the_far_island_count_for_the_replacement_and_not_for_the_goals():
    def far(learner, seed, smelt, steep, found=("kiln", "tan")):
        made = life(learner, "learner", seed, island="far")
        made["found"] = list(found)
        for exam in made["exams"].values():
            exam |= {"smelt": smelt, "steep": steep}
        return made

    lives = [far("base", seed, 0.0, 0.0, ()) for seed in range(30)] + [far("new", seed, 0.5, 0.9) for seed in range(30)]
    judged = g.compared(lives, "base", "new")
    assert {"2 causes, bog", "6 discovery, kiln", "bog and kiln, far island"} <= set(judged["better"])
    assert not {"2 causes, bog", "6 discovery, kiln"} & set(g.table(lives, "new"))
    marks, _ = g.abilities([far("new", 1, 0.5, 0.4), far("new", 2, 0.9, 0.9, ("tan",))], "new")
    assert marks == {"2 causes, bog": {1: False, 2: True}, "6 discovery, kiln": {1: True, 2: False}}
