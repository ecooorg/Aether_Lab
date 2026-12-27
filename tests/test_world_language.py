"""The language of programs: reading, meaning, failures, step counts, and two interpreters that agree."""

from __future__ import annotations

import math
import random

import pytest

from world.language import Failure, ProgramError, engine, evaluate, expand, read, reference, size, write
from world.language.reader import uses_terms

BOTH = pytest.mark.parametrize("run", [reference.evaluate, engine.evaluate], ids=["reference", "engine"])


def values(run, text: str, count: int = 6, terms=()) -> list:
    return [v.reason if isinstance(v, Failure) else v for v in run(read(text), count, terms).values]


@BOTH
@pytest.mark.parametrize(
    ("text", "wanted"),
    [
        ("n", [0, 1, 2, 3, 4, 5]),
        ("(add n 2)", [2, 3, 4, 5, 6, 7]),
        ("(sub 1 n)", [1, 0, -1, -2, -3, -4]),
        ("(mul n n)", [0, 1, 4, 9, 16, 25]),
        ("(div (sub 0 n) 2)", [0, -1, -1, -2, -2, -3]),  # rounds down
        ("(mod (sub 0 n) (add 1 2))", [0, 2, 1, 0, 2, 1]),
        ("(mod n (sub 0 2))", [0, -1, 0, -1, 0, -1]),
        ("(if (sub n 2) 1 0)", [0, 0, 0, 1, 1, 1]),
        ("(sum n)", [0, 1, 3, 6, 10, 15]),
        ("(prod (add n 1))", [1, 2, 6, 24, 120, 720]),
        ("(sum (sum 1))", [1, 3, 6, 10, 15, 21]),
        ("(loop (mul 2 s) n 1)", [1, 2, 4, 8, 16, 32]),
        ("(loop (add s i) n 0)", [0, 1, 3, 6, 10, 15]),
        ("(loop (add s n) 2 0)", [0, 2, 4, 6, 8, 10]),
        ("(loop (add s 1) (sub 0 n) 2)", [2, 2, 2, 2, 2, 2]),  # no rounds
        ("(div 1 n)", ["zero_division", 1, 0, 0, 0, 0]),
        ("(if n (div 2 n) 1)", [1, 2, 1, 0, 0, 0]),  # an unused failure does not count
        ("(sum (div 2 n))", ["zero_division"] * 6),  # a total that failed stays failed
        ("(loop (add s 1) (mul n (prod (add n 2))) 0)", [0, 6, 48, 360, 2880, "too_long"]),
    ],
)
def test_meaning(run, text, wanted):
    assert values(run, text) == wanted


@BOTH
def test_large_values_fail(run):
    grown = values(run, "(prod (add n 1))", 20)
    assert grown[14] == 1307674368000 or grown[14] == "too_big"
    assert grown[13] == 87178291200 and grown[14:] == ["too_big"] * 6
    assert values(run, "(mul (prod (add n 1)) (prod (add n 1)))", 16)[-1] == "too_big"
    limit = "(loop (mul s (add 2 (mul 2 (mul 2 2)))) (mul 2 (mul 2 (add 1 2))) 1)"  # ten twelve times
    assert values(run, limit, 1) == [10**12]
    assert values(run, f"(add 1 {limit})", 1) == ["too_big"]
    assert values(run, f"(sub 0 {limit})", 1) == [-(10**12)]


@BOTH
def test_earlier_terms_are_shown_ones_first_and_own_ones_after(run):
    rule = "(if n (add (mul 2 (a 1)) 1) (first 0))"
    assert values(run, rule, 6, [5]) == [5, 11, 23, 47, 95, 191]
    assert values(run, rule, 6, [5, 7, 9]) == [5, 11, 15, 19, 39, 79]
    assert values(run, "(a 1)", 3, [4]) == ["no_term", 4, 4]
    assert values(run, "(add (a 1) (a 2))", 3, [1, 1]) == ["no_term", "no_term", 2]
    assert values(run, "(first 1)", 2, [3]) == ["no_term", "no_term"]


@BOTH
def test_steps_are_one_per_operation_and_position(run):
    assert run(read("n"), 10).steps == 0
    assert run(read("(add n (mul 2 n))"), 10).steps == 20
    assert run(read("(sum (a 1))"), 4, [1, 1, 1, 1]).steps == 8
    # the loop itself, and two operations in every round
    assert run(read("(loop (add s (mul i 2)) n 0)"), 5).steps == 5 + 2 * (0 + 1 + 2 + 3 + 4)


@pytest.mark.parametrize(
    "text",
    ["", "(", ")", "(add n)", "(add n n) n", "3", "-1", "x", "s", "(a 7)", "(a n)", "(first 6)", "(a 0)",
     "(pow n 2)", "()",
     "(loop (sum s) n 1)", "(loop (a 1) n 1)", "(loop (loop s 1 1) n 1)", "(loop s s 1)", "(n 1)", "(add n n",
     "(add 01x n)", "(piece 1 n)", "(piece f n n n)", "__import__('os')", "p"],
)
def test_anything_else_is_refused(text):
    with pytest.raises(ProgramError):
        read(text)


def test_text_and_tree_are_the_same():
    text = "(if (mod n 2) (loop (add s i) n (first 0)) (sum (a 1)))"
    assert write(read(text)) == text
    assert size(read(text)) == 12
    assert uses_terms(read(text)) and not uses_terms(read("(sum n)"))


def test_pieces():
    pieces = {"double": ("mul", 2, "p"), "odd": ("add", ("piece", "double", "p"), 1), "two": ("sub", "p", "q")}
    program = read("(piece two (piece odd n) (piece double 1))")
    assert expand(program, pieces) == ("sub", ("add", ("mul", 2, "n"), 1), ("mul", 2, 1))
    assert size(program) == 5
    assert evaluate(program, 3, pieces=pieces).values == engine.evaluate(program, 3, pieces=pieces).values == (-1, 1, 3)
    for bad, known in [
        ("(piece none n)", pieces),
        ("(piece two n)", pieces),
        ("(piece x n)", {"x": ("add", ("piece", "x", "p"), 1)}),
        ("(loop (piece x s) n 1)", {"x": ("sum", "p")}),
    ]:
        with pytest.raises(ProgramError):
            expand(read(bad), known)


def anything(rng: random.Random, room: int, inside: bool = False):
    if room < 2 or rng.random() < 0.15:
        leaves = [0, 1, 2, "n", "n"] + (["s", "s", "i"] if inside else [("a", 1), ("a", 2), ("a", 3), ("a", 6), 
                                             ("first", 0), ("first", 1), ("first", 5)])
        return rng.choice(leaves)
    names = ["add", "sub", "mul", "div", "mod", "if"] + ([] if inside else ["sum", "prod", "loop"])
    name = rng.choice(names)
    count = {"if": 3, "sum": 1, "prod": 1, "loop": 3}.get(name, 2)
    return (name, *(anything(rng, (room - 1) // count, inside or (name == "loop" and k == 0)) for k in range(count)))


def test_both_interpreters_agree_on_ten_thousand_random_programs():
    rng = random.Random(20261226)
    failed = 0
    for _ in range(10_000):
        program = anything(rng, rng.randint(1, 30))
        assert read(write(program)) == program
        terms = [rng.choice([rng.randint(-5, 9), rng.randint(-(10**12), 10**12)]) for _ in range(rng.randint(0, 8))]
        slow, fast = reference.evaluate(program, 12, terms), engine.evaluate(program, 12, terms)
        assert slow == fast, (write(program), terms)
        failed += any(isinstance(v, Failure) for v in slow.values)
    assert 1000 < failed < 9000  # both kinds are well represented


def test_the_shared_table_tells_the_truth():
    starts = [[n * n for n in range(12)], [n * (n + 1) // 2 for n in range(12)], [2**n for n in range(12)], [7, 1] * 6]
    with engine.Table(starts, budget=30_000_000, most=200_000) as table:
        assert table.count > 10_000 and table.steps <= 30_000_000 + 10_000
        assert [bool(found) for found in table.hits] == [True, True, True, False]
        for start, found in zip(starts, table.hits, strict=True):
            assert [table.cost(e) for e in found] == sorted(table.cost(e) for e in found)
            assert len({table.values(e) for e in found}) == len(found)
            for entry in found:
                assert list(table.values(entry)[:12]) == start
        for entry in random.Random(1).sample(range(table.count), 1500):
            program = table.program(entry)
            assert evaluate(program, 24).values == table.values(entry), write(program)
            assert size(program) == table.cost(entry)


def test_the_table_is_the_same_every_time():
    def facts():
        with engine.Table([[1, 2, 3]], budget=3_000_000, most=50_000) as table:
            return table.count, table.steps, table.hits, [table.program(e) for e in table.hits[0]]

    assert facts() == facts()


def test_a_rest_that_starts_later_is_found():
    squares = [n * n for n in range(12)]
    starts = [squares, [999, *squares[1:]], [7, -8, *squares[2:]], [999, *squares[1:]]]
    with engine.Table(starts, budget=2_000_000, first=[0, 1, 2, 0], per_sequence=[8, 1, 3, 8], close_rows=1) as table:
        assert len(table.hits[1]) == 1 and len(table.hits[2]) == 3 and table.hits[0] and not table.hits[3]
        assert table.reach[0] == 12
        for row, begin in ((0, 0), (1, 1), (2, 2)):
            for entry in table.hits[row]:
                assert list(table.values(entry)[begin:12]) == squares[begin:]
    for wrong in ({"first": [0]}, {"first": [3, 0, 0, 0]}, {"per_sequence": [1]}):
        with pytest.raises(ValueError):
            engine.Table(starts, budget=1000, **wrong)


def test_simplifying_finds_what_the_table_alone_cannot():
    """Every kind of move, chains of two, operands with earlier terms, and rests that start later."""
    operands = [read(text) for text in ("n", "(a 1)", "(mul n n)", "(prod 2)", "(a 2)", "(div 2 n)", "(add n 1)")]
    kinds = engine.MOVES
    plans = [((kind, k),) for k in range(len(operands)) for kind in kinds]
    pairs = [(kind, k) for kind in ("minus", "over") for k in range(7)]
    plans += [(one, two) for one in pairs for two in pairs]
    rng, starts = random.Random(9), []
    rules = ["(sub (prod 2) (mul n n))", "(mul (prod 2) (mod n (add 1 2)))",
             "(if n (add (mul n (a 1)) n) (first 0))",
             "(if n (if (sub n 1) (sub (add (a 1) (a 2)) n) (first 1)) (first 0))",
             "(if n (add (div 2 n) n) (first 0))",
             "(if n (mul (a 1) (add n 2)) (first 0))"]
    for text in rules:
        first = [rng.randint(1, 4) for _ in range(2 if "(first 1)" in text else 1)]
        made = engine.evaluate(read(text), 20, first).values
        whole = [v for v in made if not isinstance(v, Failure)]
        starts.append(whole[:12])
    starts.append([rng.randint(-999, 999) for _ in range(12)])
    prices = [size(p) + 1 for p in operands]
    with engine.Table([], budget=3_000_000) as table:
        finds, tried, steps = engine.simplify(table, starts, operands, plans, prices=prices, budget=10**8)
        assert all(finds[:-1]) and finds[-1] == [] and tried == [7] * len(plans)
        for start, mine in zip(starts, finds, strict=True):
            assert [f.price for f in mine] == sorted(f.price for f in mine)
            for f in mine:
                program = engine.undo(plans[f.plan], operands, table.program(f.entry), f.first)
                made = reference.evaluate(read(write(program)), 12, start)
                assert made.first_wrong(start) is None, write(program)
        again, _, half = engine.simplify(table, starts, operands, plans, prices=prices, budget=steps // 3)
        assert half <= steps // 3 + 200 and sum(map(len, again)) < sum(map(len, finds))


def test_pieces_enter_the_table_as_one_value():
    pieces = [(read("(sum (mul n n))"), 2), (read("(prod (add 1 (mod n 2)))"), 2)]
    with engine.Table([], budget=2_000_000, pieces=pieces) as table:
        kept = random.Random(1).sample(range(table.count), 1500)
        for entry in kept:
            program = table.program(entry)
            assert engine.evaluate(program, 24).values == table.values(entry)
        built = [entry for entry in range(table.count) if table.pieces_in(entry)]
        assert len(built) > 100 and table.steps <= 2_100_000
        first = next(entry for entry in built if table.program(entry) == pieces[0][0])
        assert table.cost(first) == 2 and table.pieces_in(first) == [0]
    wanted = engine.evaluate(read("(add (sum (mul n n)) (prod (add 1 (mod n 2))))"), 12).values
    with engine.Table([wanted], budget=500_000) as plain:
        assert not plain.hits[0]
    with engine.Table([wanted], budget=500_000, pieces=pieces) as table:
        assert table.hits[0]
        assert table.pieces_in(table.hits[0][0]) == [0, 1]


def test_meeting_around_library_programs_finds_what_is_two_operations_away():
    def pieces(programs):
        values = [engine.evaluate(p, 12).values for p in programs]
        return engine.Pieces(programs, values, [size(p) for p in programs])

    squares, halves = ("add", ("mul", "n", "n"), 1), ("div", ("add", "n", 1), 2)  # never zero: division is exact
    library, small = pieces([squares, halves]), pieces([1, 2, "n"])
    wanted = [
        ("add", ("sum", squares), "n"),  # one operation on a piece, then one move with a small operand
        ("mul", ("sub", 2, halves), squares),  # one operation, then a move with another piece
        ("mod", squares, 2),
    ]
    starts = [engine.evaluate(p, 12).values for p in wanted]
    found, steps = engine.meet(starts, library, small, budget=10**7)
    for start, programs in zip(starts, found, strict=True):
        assert programs and engine.evaluate(programs[0], 12).values == start
    assert 0 < steps <= 10**7
    nothing, cheap = engine.meet(starts, library, small, budget=60)
    assert cheap <= 60 + 12 * len(starts) and not any(nothing[:2])


def test_meeting_takes_single_chosen_operations_on_further_programs():
    def pieces(programs):
        return engine.Pieces(programs, [engine.evaluate(p, 12).values for p in programs], [size(p) for p in programs])

    factorials = ("add", ("prod", ("add", "n", 1)), 1)
    library, small, extra = pieces([("mul", "n", "n")]), pieces([1, 2, "n"]), pieces([factorials])
    minus = engine.FORWARD.index(("sub", False))
    starts = [engine.evaluate(("sub", factorials, "n"), 12).values]
    without, _ = engine.meet(starts, library, small, budget=10**6, extra=extra)
    found, _ = engine.meet(starts, library, small, budget=10**6, extra=extra, chosen=[(0, minus, 2)])
    assert not without[0] and engine.evaluate(found[0][0], 12).values == starts[0]
    with pytest.raises(ValueError):
        engine.meet(starts, library, small, budget=10**6, extra=extra, chosen=[(1, minus, 1)])


def test_a_small_network_is_scored_and_paid_per_multiply_add():
    # one name vector and one number per row; one hidden unit that adds both, weighted twice
    net = engine.Net(vocabulary=2, width=1, features=1, hidden=1, vectors=[1.0, 3.0], first=[1.0, 1.0],
                     first_bias=[0.0], second=[2.0], second_bias=0.5)
    out, steps = engine.score(net, [[0], [1, 0], []], [[0.0], [1.0], [0.0]])
    gelu = [0.5 * x * (1 + math.erf(x / math.sqrt(2))) for x in (1.0, 5.0, 0.0)]
    assert out == pytest.approx([2 * g + 0.5 for g in gelu], rel=1e-5)
    assert steps == 1  # 3 names and 3 rows of 3 multiply-adds are less than 32
    with pytest.raises(ValueError):
        engine.score(net, [[0]], [[0.0, 1.0]])


def test_the_best_pairs_are_those_with_the_largest_sums():
    first, second = [0.0, 5.0, 2.0], [1.0, 10.0, -1.0, 4.0]
    every = sorted(((a + b, i, j) for i, a in enumerate(first) for j, b in enumerate(second)),
                   key=lambda row: (-row[0], row[1], row[2]))
    for keep in (1, 5, 12, 99):
        assert engine.best_pairs(first, second, keep) == [(i, j) for _, i, j in every[:keep]]
