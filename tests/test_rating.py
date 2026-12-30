import json

from island import rating


def life(learner, seed, score, **more):
    exams = {str(d): {"all": score, "ranking": 0.9, "ranking_by_simplicity": 0.6} for d in range(1, 8)}
    return {"arm": "learner", "change": None, "seed": seed, "learner": learner, "exams": exams, "noise_share": 0.0,
            "owner_touches": 0} | more


def test_the_hardness_of_an_island_is_taken_out():
    level = rating.levels({("good", 1): 0.9, ("weak", 1): 0.7, ("good", 2): 0.5, ("weak", 2): 0.3, ("weak", 3): 0.9})
    assert abs((level["good"] - level["weak"]) - 0.2) < 1e-6


def test_a_life_lived_twice_counts_once_and_switch_order_does_not_make_another_agent(tmp_path):
    for run, score in (("a-1", 0.5), ("b-2", 0.8)):
        (tmp_path / run).mkdir()
        (tmp_path / run / "lives.json").write_text(json.dumps([life("finder.out+hard", 1, score)]))
    broken = {"arm": "learner", "change": None, "seed": 2, "learner": "finder.hard", "failed": "x"}
    (tmp_path / "c-3").mkdir()
    (tmp_path / "c-3" / "lives.json").write_text(json.dumps([broken, life("finder.hard+out", 2, 0.6)]))
    lives = rating.read(list(tmp_path.glob("*/lives.json")))
    rows = rating.table(lives, "near")
    assert len(lives) == 2 and [(r["agent"], r["islands"]) for r in rows] == [("finder.hard+out", 2)]
    assert rows[0]["held"]["noise"] == (2, 2) and not rating.rated(rows)
    text = rating.page(lives)
    assert "A1**: `finder.hard+out`" in text and "not yet comparable" in text
