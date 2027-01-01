"""The quick test sets short lives beside those of the first learner."""

import gzip
import json

from island import quick


def life(learner, seed, all_, ranking, **more):
    return {"arm": "learner", "change": None, "seed": seed, "learner": learner,
            "exams": {"1": {"all": all_, "ranking": ranking, "ranking_by_simplicity": 0.5}}} | more


def test_it_reads_usual_lives_and_sets_them_beside_the_base(tmp_path):
    lives = [life("theorist.a+b", 1, 0.9, 0.6), life("theorist.a+b", 2, 1.0, None), life("theorist.a+b", 3, 0.8, 0.9),
             life("ideas.a", 1, 0.7, 0.8), life("ideas.a", 2, 0.8, 0.9), life("ideas.a", 3, 0.6, 0.7),
             life("ideas.a", 1, 0.1, 0.1, island="far"), life("ideas.a", 1, 0.1, 0.1, change="rule"),
             {"arm": "learner", "change": None, "seed": 4, "learner": "ideas.a", "failed": "x"}]
    path = tmp_path / "lives.json.gz"
    path.write_bytes(gzip.compress(json.dumps(lives).encode()))
    told = quick.read([path])
    assert sorted(told["ideas.a"]) == [1, 2, 3] and told["ideas.a"][1]["1"]["all"] == 0.7
    gain, error = quick.beside(told["theorist.a+b"], told["ideas.a"], "1", "all")
    assert abs(gain - 0.2) < 1e-9 and error < 1e-9
    assert abs(quick.beside(told["theorist.a+b"], told["ideas.a"], "1", "ranking")[0]) < 1e-9
    assert [quick.held(told["theorist.a+b"][seed]["1"]) for seed in (1, 2, 3)] == [False, None, True]
    text = quick.table(told, "ideas.a")
    assert "| theorist+b | 1 | 3 | 0.900 | +0.200" in text and "1 of 2" in text
