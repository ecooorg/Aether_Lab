import pytest

from ace.program_learning.dsl import (
    DslError, ExecLimits, Meter, ParseError, Program, ResourceError, TypeCheckError, depth, parse_text, run, run_text, size, to_text,
)


def test_programs_run_and_are_deterministic():
    assert run_text("(sum (filter_even (unique x)))", [1, 2, 2, 4, 5]) == 6
    assert run_text("(take:3 (reverse (sort x)))", [5, 1, 9, 2]) == [9, 5, 2]
    assert run_text("(sub (max x) (min x))", [3, 9, -2]) == 11
    assert run_text("(sort x)", []) == []
    assert run_text("(max x)", []) == 0
    for _ in range(3):
        assert run_text("(map_mod:3 (map_add:-1 x))", [4, 7]) == [0, 0]


def test_text_round_trip_and_measures():
    text = "(take:3 (reverse (sort (unique x))))"
    expr = parse_text(text)
    assert to_text(expr) == text
    assert size(expr) == 5 and depth(expr) == 5


@pytest.mark.parametrize("text", ["(sort", "sort)", "(foo x)", "(take:99 x)", "(take x)", "(sort 3)", "(sub x x)", "(sort y)", "()", "",
                                  "(sort x) (sort x)", "(add_k:1 x)", "(filter_gt x)", "(map_mod:0 x)"])
def test_invalid_programs_are_rejected(text):
    with pytest.raises(DslError):
        run_text(text, [1, 2])


def test_parser_limits():
    with pytest.raises(ParseError):
        parse_text("(sort " * 40 + "x" + ")" * 40)  # too deep
    with pytest.raises(ParseError):
        parse_text("(concat " * 33 + "x x" + " x)" * 32)  # too many nodes
    with pytest.raises(ParseError):
        parse_text("(sort x)" + " " * 3000)  # too long


def test_step_budget_and_integer_range():
    heavy = "(sum (map_mul:9 (map_mul:9 (map_mul:9 (map_mul:9 (map_mul:9 (map_mul:9 (map_mul:9 (map_mul:9 (map_mul:9 (map_mul:9 x)))))))))))"
    with pytest.raises(DslError):
        run_text(heavy, [9] * 10)  # integer range
    with pytest.raises(ResourceError):
        run(Program.parse("(sum (sort (reverse (sort x))))"), {"x": list(range(200))}, limits=ExecLimits(max_steps=100))
    meter = Meter(1_000)
    run(Program.parse("(sum x)"), {"x": [1, 2, 3]}, meter=meter)
    assert 0 < meter.steps < 20


def test_input_validation():
    with pytest.raises(TypeCheckError):
        run(Program.parse("(sum x)"), {"x": [1, "a"]})
    with pytest.raises(TypeCheckError):
        run(Program.parse("(sum x)"), {"x": [True]})
    with pytest.raises(TypeCheckError):
        run(Program.parse("(sum x)"), {"y": [1]})
    with pytest.raises(ResourceError):
        run(Program.parse("(sum x)"), {"x": list(range(300))})


def test_skill_calls_are_typed_and_nesting_is_bounded():
    class Skill:
        def __init__(self, text):
            self.program = Program.parse(text)

    skills = {"top": Skill("(take:3 (reverse (sort x)))"), "total": Skill("(sum (@top x))")}
    assert run(Program.parse("(@total (unique x))"), {"x": [1, 1, 9, 8, 7, 6]}, skills=skills) == 24
    with pytest.raises(TypeCheckError):
        run(Program.parse("(@missing x)"), {"x": [1]}, skills=skills)
    with pytest.raises(TypeCheckError):
        run(Program.parse("(sort (@total x))"), {"x": [1]}, skills=skills)
    loop = {"a": Skill("(@b x)"), "b": Skill("(@a x)")}
    with pytest.raises(DslError):
        run(Program.parse("(@a x)"), {"x": [1]}, skills=loop)
