"""The varied families: known answers worked out by hand, and levels that really ask for something."""

import random

from polygon import curriculum, tasks, varied

BY_HAND = {
    "clamped_total": (5, [4, 4, -7, 3], 3),  # 4, 5, 0, 3
    "covered_points": (3, [0, 1, 10], 7),  # 0..3 and 10..12
    "spaced_choice": (3, [5, 1, 2, 4, 9], 3),  # 1, 4, 9
    "few_distinct": (2, [1, 2, 1, 3, 3, 1, 2], 4),  # 1, 3, 3, 1
    "narrow_slices": (2, [1, 3, 6], 4),  # three single values and [1, 3]
    "look_back": (2, [1, 2, 3, 0, 5], 3),  # index 2 looks back 2, index 4 looks back 1
    "last_left": (2, [1, 2, 3, 4, 5], 3),
    "queue_peak": (5, [7, -9, 1, 5], 6),  # 2, 6, 2, 2
}


def test_references_give_the_answers_worked_out_by_hand():
    made = {family[0]: family[3] for family in varied.FAMILIES}
    assert set(made) == set(BY_HAND)
    for name, (param, values, answer) in BY_HAND.items():
        assert made[name](param)(list(values)) == answer, name
        assert made[name](param)([]) == 0, name


def test_levels_are_offered_differ_and_have_telling_examples():
    offered = tasks.open_ids([])
    for name, _, _, make, params, inputs in varied.FAMILIES:
        assert f"{name}_l0" in offered and f"{name}_l1" not in offered
        lists = [inputs(0, 3)(random.Random(seed)) for seed in range(30)]
        answers = [tuple(make(param)(list(v)) for v in lists) for param in params]
        assert len(set(answers)) == len(params), name  # no two levels are the same task
        for level in range(len(params)):
            shown = {example["output"] for example in tasks.get(f"{name}_l{level}").examples()}
            assert len(shown) >= 2, (name, level)
    assert len({item.task_id for item in curriculum.levels()}) == len(curriculum.levels())
