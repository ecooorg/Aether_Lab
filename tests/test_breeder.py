from island import breeder
from island.ideas import PARTS


def life(learner, share=0.9, ranking=0.9, noise=0.0, days=None, seed=1, **more):
    exams = {str(d): {"all": s, "ranking": ranking, "ranking_by_simplicity": None if ranking is None else 0.6}
             for d, s in enumerate(days or [share] * 7, 1)}
    return {"arm": "learner", "change": None, "seed": seed, "learner": learner, "exams": exams,
            "noise_share": noise} | more


def test_the_weakest_bar_ranks_before_the_exam():
    steady = [life("finder.hard", 0.8, seed=s) for s in (1, 2)]
    noisy = [life("finder.hunger", 0.99, seed=1), life("finder.hunger", 0.99, noise=0.05, seed=2)]
    assert [m for m, _, _ in breeder.ranked(noisy + steady)] == ["finder.hard", "finder.hunger"]
    assert breeder.held(life("finder.hard", days=[0.9, 0.8]))[2] is False
    assert breeder.held(life("finder.hard", days=[0.6, 0.55]))[2] is True
    assert breeder.held(life("finder.hard", 1.0, ranking=None))[0] is None
    assert breeder.held(life("finder.hard", 0.0, ranking=None))[0] is False


def test_a_broken_life_holds_nothing_and_controls_are_not_read():
    broken = {"arm": "learner", "change": None, "seed": 2, "learner": "finder.hard", "failed": "x"}
    assert breeder.fitness([life("finder.hard"), broken]) == (0.0, 0.0)
    assert breeder.ranked([life("finder.hard") | {"arm": "aimless"}, life("finder.out") | {"change": "body"}]) == []


def test_a_generation_keeps_the_best_and_proposes_only_new_mixtures():
    start = ["finder.hard+hunger", "finder.out"]
    first = breeder.proposal([], 0, start)
    assert len(first) == len(set(first)) == breeder.SIZE and first[0] == "finder.hard+hunger"
    assert all(breeder.genes(m) <= set(PARTS) for m in first)
    lived = [life(m, 0.5 + i / 100) for i, m in enumerate(first)]
    second = breeder.proposal(lived, 1, [])
    assert second[: breeder.ELITE] == first[::-1][: breeder.ELITE]
    assert not set(second[breeder.ELITE:]) & set(first) and len(set(second)) == breeder.SIZE
    assert second == breeder.proposal(lived, 1, [])
