import random

from island import intuition, intuition_worlds


def test_a_question_is_told_by_the_effects_of_its_context():
    example = intuition_worlds.episode(random.Random(0), queries=12)
    assert len(example["candidates"]) == 4 and all(example["candidates"])
    for verb, flat, label, bits in example["context"]:
        assert len(flat) in (3, 6) and 0 <= label < len(example["candidates"][verb])
        assert all(0 <= bit < intuition.WIDTH for bit in bits)
    for verb, _, label in example["queries"]:
        assert label is None or 0 <= label < len(example["candidates"][verb])


def test_the_same_act_is_kept_once_and_as_last_seen():
    log = [("heat", ((0, 0, 0),), ((0, 0, 5),)), ("wet", ((0, 0, 0),), ((0, 0, 0),)),
           ("heat", ((0, 0, 0),), ((0, 0, 0),))]
    items = intuition.distinct(log)
    assert [verb for verb, _, _ in items] == ["wet", "heat"]
    assert intuition.label_of([], items[-1][2]) == 0
