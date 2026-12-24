import json
import random

from polygon import curriculum, generated, refill, tasks, varied


def test_catalogue_is_valid_pure_data():
    fams = generated.families(len(generated.catalogue()))
    assert len(fams) == 36
    ids = set()
    for f in fams:
        for level, param in enumerate(f[4]):
            values = f[5](param, level)(random.Random(level))
            assert isinstance(f[3](param)(values), int)
            task_id = f"{f[0]}_l{level}"
            assert tasks.TASK_ID.match(task_id)
            ids.add(task_id)
    assert len(ids) == 144


def test_config_controls_how_many_families_are_active(tmp_path):
    path = tmp_path / "c.json"
    path.write_text(json.dumps({"generated_families": 3}))
    assert generated.active_count(path) == 3
    path.write_text("{bad")
    assert generated.active_count(path) == 0
    assert generated.active_count(tmp_path / "missing.json") == 0
    assert len(curriculum.FAMILIES) == 14 + len(varied.FAMILIES) + generated.active_count()


def test_refill_grows_only_when_a_participant_runs_short():
    assert refill.decide(0, {"a": 9, "b": 9}, 6, 3, 36) == 0
    assert refill.decide(0, {"a": 9, "b": 2}, 6, 3, 36) == 3
    assert refill.decide(35, {"a": 0}, 6, 3, 36) == 36
    assert refill.decide(36, {"a": 0}, 6, 3, 36) == 36
    assert refill.decide(5, {}, 6, 3, 36) == 5


def test_fresh_counts_ignore_other_projects_and_rejections():
    offered = sorted(tasks.open_ids([]))
    fixed = [t for t in offered if not tasks.get(t).family]  # accepting one of these opens no further level
    recs = [
        {"project": {"id": "a"}, "verdict": "accepted", "task": {"id": fixed[0]}},
        {"project": {"id": "a"}, "verdict": "rejected", "task": {"id": fixed[1]}},
        {"project": {"id": "b"}, "verdict": "accepted", "task": {"id": fixed[2]}},
    ]
    counts = refill.fresh_counts(recs, ["a", "b"])
    assert counts == {"a": len(offered) - 1, "b": len(offered) - 1}


def test_a_task_failing_for_an_hour_is_parked_for_a_day_and_others_continue():
    import random
    from datetime import UTC, datetime, timedelta

    from polygon import propose

    now = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)

    def rec(task, minutes_ago, verdict="rejected"):
        stamp = (now - timedelta(minutes=minutes_ago)).isoformat()
        return {"task": {"id": task}, "verdict": verdict, "created_at": stamp, "project": {"id": "lab"}}

    hard = [rec("unique_sorted", m) for m in (5, 15, 25, 35, 45, 70)]
    quick = [rec("dedupe_stable", m) for m in (1, 2, 3, 4, 5, 6)]  # six attempts but only five minutes: not yet
    assert propose.parked_tasks(hard + quick, now) == {"unique_sorted"}
    assert propose.parked_tasks(hard + [rec("unique_sorted", 3, "accepted")], now) == set()
    table = propose.task_table(hard + quick, 50, now)
    assert table["unique_sorted"]["parked"] and not table["dedupe_stable"]["parked"]
    assert all(propose.choose_task(table, random.Random(s)) != "unique_sorted" for s in range(30))
    later = now + timedelta(hours=25)
    assert propose.parked_tasks(hard, later) == set()  # the day is over, the task returns
