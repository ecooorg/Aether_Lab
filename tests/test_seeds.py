from island.seeds import ranges, used


def test_ranges():
    assert ranges({3, 1, 2, 7}) == "1-3, 7"
    assert ranges(set()) == ""


def test_used_by_island_kind():
    lives = [{"seed": 2}, {"seed": 1}, {"seed": 9, "island": "far"}, {"learner": "x"}]
    assert used(lives) == {"first": {1, 2}, "far": {9}}
