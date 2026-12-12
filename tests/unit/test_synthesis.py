from benchmarks.datasets import make_splits
from benchmarks.task_families import BY_NAME, TASKS

from ace.core.limits import Budget, Limits
from ace.program_learning.cegis import LearnConfig, learn
from ace.program_learning.dsl import Program, to_text
from ace.program_learning.refinement import refine
from ace.program_learning.synthesizer import synthesize
from ace.skill_library.registry import LoadedSkill
from ace.verification.counterexamples import Counterexample, find, shrink, check_case


def examples(task, count=6, seed=0):
    return [(list(x), task.check(list(x))) for x in make_splits(task.name, seed).train[:count]]


def test_smallest_matching_program_is_found():
    result = synthesize(examples(BY_NAME["sorted_unique"]))
    assert result.status == "found" and to_text(result.expr) == "(sort (unique x))" and result.size == 3


def test_search_is_deterministic_and_reports_budget():
    first = synthesize(examples(BY_NAME["sum_even"]))
    second = synthesize(examples(BY_NAME["sum_even"]))
    assert to_text(first.expr) == to_text(second.expr) and first.candidates == second.candidates
    cut = synthesize(examples(BY_NAME["value_span"]), max_candidates=50)
    assert cut.status == "budget" and cut.expr is None


def test_no_examples_means_no_program():
    assert synthesize([]).status == "exhausted"


def test_library_skill_shortens_the_search():
    skills = {"top3_desc": LoadedSkill(Program.parse("(take:3 (reverse (sort x)))"))}
    task = BY_NAME["sum_top3_unique"]
    split = [(list(x), task.check(list(x))) for x in make_splits(task.name, 0).train[:6]]
    plain = synthesize(split, max_candidates=300_000)
    with_skill = synthesize(split, skills=skills, max_candidates=300_000)
    assert with_skill.status == "found" and with_skill.size < (plain.size or 99)


def test_cegis_converges_on_every_task_without_skills_where_possible():
    for task in TASKS:
        if task.prerequisites:
            continue
        result = learn(task, Budget(Limits(max_candidates=60_000)), LearnConfig())
        assert result.status == "converged", task.name
        assert result.oracle_queries > 0 and result.candidates > 0


def test_counterexample_refinement_adds_the_shrunk_failing_input():
    task = BY_NAME["count_above_2"]
    result = learn(task, Budget(Limits(max_candidates=60_000)), LearnConfig())
    assert result.counterexamples and len(result.examples) > 3
    assert all(len(c.input) <= 3 for c in result.counterexamples)


def test_single_shot_ablation_does_not_refine():
    result = learn(BY_NAME["count_above_2"], Budget(Limits(max_candidates=60_000)), LearnConfig(refine=False))
    assert result.status == "single_shot" and not result.counterexamples


def test_budget_exhaustion_is_reported_not_hidden():
    result = learn(BY_NAME["value_span"], Budget(Limits(max_candidates=500)), LearnConfig())
    assert result.status == "budget" and result.program is None


def test_counterexample_search_shrinks_and_uses_the_checker():
    task = BY_NAME["sum_even"]
    wrong = lambda x: sum(v for v in x if v % 2 == 1)  # noqa: E731
    found = find(wrong, task.check, task.name, seed=1)
    assert found is not None and len(found.input) <= 2
    assert shrink(wrong, task.check, found) == found
    assert check_case(task.check, task.check, [1, 2]) is None


def test_refine_does_not_duplicate_examples():
    ce = Counterexample((1, 2), 3, 0, "x")
    once = refine([([5], 5)], ce)
    assert refine(once, ce) == once and len(once) == 2
