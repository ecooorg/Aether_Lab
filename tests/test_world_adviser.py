from world.adviser import EXAMPLES, judge, prompt_head, trial
from world.language.engine import evaluate
from world.language.reader import read


def test_every_example_is_right_on_its_own_terms():
    for text, first in EXAMPLES:
        terms = evaluate(read(text), 15, terms=first).values
        assert all(isinstance(value, int) for value in terms)
        assert judge(text, terms) == "right"


def test_outcomes():
    squares = [n * n for n in range(15)]
    assert judge("(mul n n)", squares) == "right"
    assert judge("(mul n n)", squares[:12] + [0, 0, 0]) == "wrong"
    assert judge("(mul n 2)", squares) == "miss"
    assert judge("(mul n", squares) == "invalid"
    assert judge("(a 7)", squares) == "invalid"


def test_the_first_program_that_fits_the_shown_terms_is_the_answer():
    squares = tuple(n * n for n in range(15))
    result = trial([squares], lambda prompt: ["(a", "n", "(mul n n)", "(never)"], seconds=60)
    assert result["solved"] == [0] and result["false"] == []
    assert result["proposals"] == {"right": 1, "wrong": 0, "miss": 1, "invalid": 1}
    assert prompt_head().count("sequence:") == len(EXAMPLES)
