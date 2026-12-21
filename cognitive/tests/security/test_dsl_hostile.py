import pytest

from ace.program_learning.dsl import DslError, ExecLimits, Program, run, run_text


@pytest.mark.parametrize("text", [
    "(__import__ x)", "(eval x)", "(open x)", "(exec x)", "(getattr x)", "(sort x)(sort x)", "(sort x) # comment", "(sort\x00 x)",
    "(@ x)", "(@../x x)", "(@a/b x)", "(take:-1 x)", "(take:1000000 x)", "(map_add:99999999999999999999 x)", "(map_add:1.5 x)", "(filter_gt:abc x)",
    "(sum (sum x))", "(concat x)", "(sort x x)", "sort", "x x", "'x", '"x"', "(sort 'x')",
])
def test_hostile_text_is_rejected_without_executing_anything(text):
    with pytest.raises(DslError):
        run_text(text, [1, 2, 3])


def test_deep_and_wide_programs_are_bounded_before_evaluation():
    with pytest.raises(DslError):
        Program.parse("(sort " * 1000 + "x" + ")" * 1000)
    with pytest.raises(DslError):
        Program.parse("(sort x)" + "A" * 100_000)


def test_resource_exhaustion_raises_instead_of_hanging():
    big = list(range(256))
    program = Program.parse("(sum (concat (concat x x) (concat x x)))")
    with pytest.raises(DslError):
        run(program, {"x": big}, limits=ExecLimits(max_steps=50))


def test_values_cannot_overflow_the_integer_range():
    with pytest.raises(DslError):
        run_text("(map_mul:9 (map_mul:9 (map_mul:9 (map_mul:9 (map_mul:9 (map_mul:9 (map_mul:9 (map_mul:9 (map_mul:9 x))))))))", [9, 9, 9, 9])


def test_programs_cannot_mutate_their_input():
    data = [3, 1, 2]
    run_text("(sort x)", data)
    assert data == [3, 1, 2]


@pytest.mark.parametrize("text", ["(reverse x)", "(sort x)", "(take:1 x)", "(drop:0 x)", "(unique x)", "(filter_gt:0 x)"])
@pytest.mark.parametrize("value", [10**9 + 1, -(10**9) - 1, 10**12])
def test_inputs_outside_the_integer_range_are_rejected_before_any_operation(text, value):
    """Audit P1: pass-through operations used to return inputs beyond MAX_ABS unchanged."""
    with pytest.raises(DslError):
        run_text(text, [1, value])


def test_the_range_boundary_itself_is_accepted():
    assert run_text("(sort x)", [10**9, -(10**9), 0]) == [-(10**9), 0, 10**9]
    with pytest.raises(DslError):
        run(Program.parse("(sum (take:1 x))", params=(("x", "list"),)), {"x": [10**9 + 1]})


def test_an_oversized_list_input_is_rejected_before_it_is_walked():
    class Exploding(list):
        def __iter__(self):
            raise AssertionError("the list was walked before its length was checked")

    program = Program.parse("(sort x)")
    with pytest.raises(DslError):
        run(program, {"x": Exploding(range(10_000))})
