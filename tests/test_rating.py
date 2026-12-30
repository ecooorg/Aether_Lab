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


def test_a_bar_not_held_still_says_how_near_it_came_and_what_was_missing():
    own = life("finder.hard", 1, 0.8, noise_share=0.04, owner_touches=0)
    rule = life("finder.hard", 1, 0.6) | {"change": "rule"}
    chance = life("finder.hard", 1, 0.8) | {"arm": "aimless"}
    ranking, noise, fall, anew, initiative = rating.margins(own, rule, chance)
    assert ranking == fall == (1.0, 0.0)
    assert noise[0] == 0.5 and abs(noise[1] - 0.02) < 1e-9
    assert abs(anew[0] - 0.75 / 0.8) < 1e-9 and abs(anew[1] - 0.05) < 1e-9
    assert abs(initiative[0] - 0.5) < 1e-9 and abs(initiative[1] - 0.1) < 1e-9


def test_the_other_goals_are_counted_where_every_life_beside_was_lived():
    exams = {str(d): {"all": 0.8, "day1_laws": 0.4, "unseen": 0.9} for d in range(1, 8)}
    lived = {}
    for seed in range(rating.ENOUGH):
        for arm, change in (("learner", None), *rating.BESIDE):
            r = {"exams": exams, "found": ["a", "b"] if arm == "learner" and change != "harm" else ["a"],
                 "noticed_at": 9 if change == "body" else None, "changed_at": 5, "undone_on_days": [5]}
            if arm in ("forgetful", "rote"):
                r["exams"] = {"7": {"all": 0.8, "day1_laws": 0.3, "unseen": 0.1}}
            if arm == "unkept":
                r["exams"] = {"7": {"all": 0.2}}
            lived["near", "finder.hard", arm, change, seed] = r
    (row,) = rating.complete(lived, "near")
    body, memory, unseen, discovery, harm = row["cells"]
    assert body == unseen == discovery == harm == (rating.ENOUGH, 1.0)
    assert memory[0] == 0 and abs(memory[1] - 0.4 / 0.6) < 1e-9
    assert not rating.complete({k: v for k, v in lived.items() if k[2] != "rote"}, "near")
