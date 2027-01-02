"""The seven marks from the lives of `island.run`. The bars are those of README.md and are not changed after a run.
Three were reworded by the Owner on 30.12.2026 (README.md says how); results judged before stand under the old words.
On 31.12.2026 the Owner stopped counting memory where it cannot be met: there the forgetful copy solves more than half,
so twice its share is more than all.

`python -m island.judge result.json [more.json]`
"""

import json
import sys

EXACT = 1e-9  # a share that stands on the bar itself is not moved off it by floating point


def _last(life):
    return life["exams"][max(life["exams"], key=int)]


def marks(lives: list[dict]) -> dict:
    """goal -> (passed or None when the lives needed are missing, one value per world)."""
    by = {(r["arm"], r["change"] or "none", r["seed"]): r for r in lives}
    seeds = sorted({r["seed"] for r in lives})

    def need(*keys):
        return all((arm, change, seed) in by for arm, change in keys for seed in seeds)

    def mark(keys, one, at_least=None):
        if not seeds or not need(*keys):  # no lives are not a pass
            return None, []
        values = [one(lambda arm, change="none", s=seed: by[arm, change, s]) for seed in seeds]
        counted = [v[0] for v in values if v[0] is not None]  # None: the island has nothing to measure this by
        passed = sum(counted) >= (at_least or len(counted)) if counted else None
        return passed, [v[1] for v in values]

    def rank(get):
        exams = get("learner")["exams"]
        erring = [exams[day] for day in sorted(exams, key=int) if exams[day]["all"] < 1]
        if not erring:
            return None, (None, None)  # every task solved all week: no order to foretell, the island is not counted
        # the last exam in which something failed (Owner, 2.1.2027, before generation 11 was read); the bars stay
        a, b = erring[-1]["ranking"], erring[-1]["ranking_by_simplicity"]
        return a is not None and b is not None and a >= 0.70 and a >= b + 0.05, (a, b)

    def body(get):
        r, quiet = get("learner", "body"), get("learner")
        ok = r["noticed_at"] is not None and r["noticed_at"] >= r["changed_at"] and quiet["noticed_at"] is None
        return ok, (r["noticed_at"], r["changed_at"], quiet["noticed_at"])

    def memory(get):
        a, b = _last(get("learner")).get("day1_laws"), _last(get("forgetful")).get("day1_laws")
        if a is None and b is None:  # the far island's exam has no such share
            return None, (a, b)
        if b is not None and b > 0.5 + EXACT:  # twice the forgetful copy's share is more than there is
            return None, (a, b)
        return a is not None and b is not None and a > 0 and a >= 2 * b, (a, b)

    def curiosity(get):
        r, floor = get("learner"), get("random")
        ok = r["noise_share"] <= 0.02 and len(r["found"]) >= 1.5 * len(floor["found"])
        return ok, (r["noise_share"], len(r["found"]), len(floor["found"]))

    def initiative(get):
        r, other = get("learner"), get("aimless")
        a, b = _last(r)["all"], _last(other)["all"]  # skills: the share of exam tasks it can do
        halved = b < 1 and 1 - a <= (1 - b) / 2 + EXACT  # half the errors of chance goals, where chance makes any
        return halved and r["owner_touches"] == 0, (a, b, r["owner_touches"])

    def world(get):
        a, b = _last(get("learner"))["unseen"], _last(get("rote"))["unseen"]
        after, usual = get("learner", "rule")["exams"], get("learner")["exams"]
        back = after["5"]["all"] / usual["5"]["all"] if usual["5"]["all"] else 0.0
        return a >= 2 * b and back >= 0.8, (a, b, round(back, 2))

    def discovery(get):
        new = sorted(set(get("learner")["found"]) - set(get("random")["found"]))
        return bool(new), len(new)

    def growth(get):
        shares = [e["all"] for _, e in sorted(get("learner")["exams"].items(), key=lambda x: int(x[0]))]
        fall = max((a - b for i, a in enumerate(shares) for b in shares[i + 1:]), default=0.0)
        harmed, without = get("learner", "harm"), get("unkept", "harm")
        caught = bool(harmed["undone_on_days"]) and _last(harmed)["all"] > _last(without)["all"]
        return fall <= 0.05 + EXACT and caught, (round(fall, 3), harmed["undone_on_days"], _last(without)["all"])

    L, plain = ("learner", "none"), ("random", "none")
    return {
        "1 self: ranks what it will manage": mark([L], rank),
        "1 self: notices a changed body": mark([L, ("learner", "body")], body, at_least=max(1, len(seeds) - 1)),
        "2 memory": mark([L, ("forgetful", "none")], memory),
        "3 curiosity": mark([L, plain], curiosity),
        "4 initiative": mark([L, ("aimless", "none")], initiative),
        "5 understanding": mark([L, ("rote", "none"), ("learner", "rule")], world),
        "6 discovery": mark([L, plain], discovery),
        "7 growth": mark([L, ("learner", "harm"), ("unkept", "harm")], growth),
    }


def main() -> None:
    lives = []
    for path in sys.argv[1:]:
        with open(path, encoding="utf-8") as source:
            lives += json.load(source)
    for goal, (passed, values) in marks(lives).items():
        print(f"{goal}: {'not measured' if passed is None else 'PASS' if passed else 'fail'}  {values}")


if __name__ == "__main__":
    main()
