import json
from concurrent.futures import ThreadPoolExecutor

from island import breeder, conveyor


def made(job):
    arm, seed, change, learner, _, days, _ = job
    exams = {d: {"all": 0.9, "ranking": 0.9, "ranking_by_simplicity": 0.6} for d in range(1, days + 1)}
    return {"arm": arm, "change": change, "seed": seed, "learner": learner, "exams": exams, "noise_share": 0.0,
            "owner_touches": 0}


def ticking(steps):
    moments = iter(range(steps))
    return lambda: 60 * next(moments, steps)


def test_first_visits_share_islands_and_a_leader_is_visited_on_new_ones(tmp_path):
    out = tmp_path / "lives.json"
    lives = conveyor.run(["finder.hard", "finder.out"], 601, 9, 0, str(out), made, 7,
                         pool=ThreadPoolExecutor(2), workers=2, clock=ticking(10))
    visits: dict = {}
    for r in lives:
        visits.setdefault(r["learner"], set()).add(r["seed"])
    assert len(lives) == len(breeder.LIVES.split(",")) * conveyor.BLOCK * 8 and out.exists()
    assert all({601, 602, 603, 604} <= seeds for seeds in visits.values())
    assert any(605 in seeds for seeds in visits.values()) and len(visits) > 2


def test_the_given_mixtures_come_first_and_every_fourth_pick_is_a_leader():
    start = ["finder.hard", "finder.out"]
    assert conveyor.pick(1, start, [], {}, None) == "finder.hard"
    assert conveyor.pick(2, start, [], {"finder.hard": 1}, None) == "finder.out"
    lived = [json.loads(json.dumps(made(j[:5] + (7,) + j[6:]))) for j in conveyor.jobs_of("finder.out", 0, 1)]
    assert conveyor.pick(4, start, lived, {"finder.hard": 1, "finder.out": 1}, None) == "finder.out"


def test_machines_share_out_the_given_mixtures_and_revisit_on_islands_of_their_own():
    start = ["finder.hard", "finder.out", "finder.diary"]
    assert conveyor.pick(1, start, [], {}, None, start[1::2]) == "finder.out"
    assert [conveyor.block(0, p, 3) for p in range(3)] == [0, 0, 0]
    later = [conveyor.block(v, p, 3) for v in (1, 2) for p in range(3)]
    assert later == [1, 2, 3, 4, 5, 6]
