from island import report


def life(arm, seed, change=None):
    exams = {str(d): {"all": 0.8, "ranking": 0.9, "ranking_by_simplicity": 0.6, "day1_laws": 0.4, "unseen": 0.9}
             for d in range(1, 8)}
    return {"arm": arm, "change": change, "seed": seed, "learner": "finder.out+hard", "exams": exams,
            "noise_share": 0.0, "owner_touches": 0, "found": ["a", "b"], "noticed_at": None, "changed_at": 5,
            "undone_on_days": []}


def test_a_bar_is_counted_only_where_its_lives_were_lived():
    table = report.counts([life("learner", 1), life("learner", 2), life("learner", 1, "rule")])
    row = table["finder.hard+out"]
    assert row["islands"] == 2 and row["held"]["noise"] == (2, 2) and row["held"]["anew"] == (1, 1)
    assert "memory" not in row["held"] and "initiative" not in row["held"]
    assert "finder.hard+out" in report.written(table)
