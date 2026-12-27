"""A slot formula is read and computed as data, with nothing but its inputs (step 05.1)."""

import pytest

from world.session import slots


def test_a_hand_rule_written_as_a_formula():
    tree = slots.formula("keep_piece", "(sub (mul uses saved) age)")
    assert slots.value(tree, {"uses": 3, "saved": 5, "age": 4}) == 11
    choose = slots.formula("ask_value", "(if (sub rivals 1) (mul doubt questions) 0)")
    assert slots.value(choose, {"rivals": 2, "questions": 10, "doubt": 500}) == 5000
    assert slots.value(choose, {"rivals": 1, "questions": 10, "doubt": 500}) == 0


@pytest.mark.parametrize("text", ["(sum uses)", "(a 1)", "(add uses forecast)", "n", "__import__", "(add uses)",
                                  "(add " * 80 + "1" + " 1)" * 80])
def test_nothing_else_is_a_formula(text):
    with pytest.raises(slots.NotASlot):
        slots.formula("keep_piece", text)


def test_an_unknown_slot_and_broken_arithmetic():
    with pytest.raises(slots.NotASlot):
        slots.formula("nothing", "1")
    assert slots.value(slots.formula("keep_piece", "(div uses 0)"), {"uses": 1}) is None
    huge = slots.formula("keep_piece", "(mul uses (mul uses uses))")
    assert slots.value(huge, {"uses": 10**12}) is None
