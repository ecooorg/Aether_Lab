"""Many lives over machines: `python -m island.trial --learners third,ideas.dream+book --seeds 21-26 --out x.json`

A learner is `first`, `second`, `third` or `ideas.` with the switches of `ideas.py` joined by `+`. `--design 128` takes
in place of `--learners` a balanced choice of 128 mixtures of the first eleven switches: every switch is on in half of
them, every pair meets in all four ways, so that the worth of each and of each pair can be read from all lives at once.
In `--lives` a pair may begin with the island it is for: `learner.none,far.learner.none` lives on both kinds of island.
`--cases` adds the memory behind the forecasts of day 7 (`foretell.py`; ideas learners only).
`--part 3 --parts 20` lives the share of one machine; `--join folder` puts the shares together again.
`--conveyor 65` starts from `--learners` and breeds, lives and selects for that many minutes (`conveyor.py`).
"""

import argparse
import json
import multiprocessing
import random
from pathlib import Path

from . import conveyor, far_run, late_run
from .foretell import noted
from .ideas import PARTS
from .run import CHANGES, life
from .world import WEEK

# the switches after the seventh are products of the first seven (resolution 5: no switch, no pair hidden by a pair)
DESIGNED = PARTS[:11]  # `inquest` came after this choice was made
PRODUCTS = ((0, 1, 2, 6), (1, 2, 3, 4), (0, 2, 3, 5), (0, 1, 2, 3, 4, 5, 6))


KINDS = ("near", "far", "late")


def placed(pair: str, island: str) -> tuple[str, str, str]:
    """(island, arm, change) of `arm.change` or `island.arm.change`."""
    parts = pair.split(".")
    return (island, *parts) if len(parts) == 2 else tuple(parts)


def mixtures(count: int = 128) -> list[str]:
    if count != 128:
        raise ValueError("the balanced choice is made for 128 mixtures")
    names = []
    for number in range(count):
        signs = [1 if number >> k & 1 else -1 for k in range(7)]
        for product in PRODUCTS:
            sign = 1
            for k in product:
                sign *= signs[k]
            signs.append(sign)
        names.append("ideas." + "+".join(part for part, sign in zip(DESIGNED, signs, strict=True) if sign > 0))
    return names


def numbers(text: str) -> list[int]:
    out: list[int] = []
    for piece in text.split(","):
        first, _, last = piece.partition("-")
        out += range(int(first), int(last or first) + 1)
    return out


def _life(job):
    try:
        if job[6:] in (("far",), ("late",)):
            runner = far_run if job[6] == "far" else late_run
            return runner.life(*job[:3], learner=job[3], days=job[5]) | {"learner": job[3]}
        watch = noted if job[4] and job[0] == "learner" else None
        return life(*job[:3], learner=job[3], watch=watch, days=job[5]) | {"learner": job[3]}
    except Exception as fault:  # one fault must not lose the lives of a whole machine
        return {"arm": job[0], "seed": job[1], "change": job[2], "learner": job[3], "failed": repr(fault)}


def named(learners: str) -> list[str]:
    names = learners.split(",")
    if "aether" in names:  # the agent's home is read only when it is asked for
        from agent import resolve

        names = [resolve(name) for name in names]
    return names


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--learners", default="third")
    parser.add_argument("--design", type=int)
    parser.add_argument("--arms", default="learner")
    parser.add_argument("--changes", default="none")
    parser.add_argument("--lives", help="arm.change pairs in place of both, such as learner.none,unkept.harm")
    parser.add_argument("--seeds", default="21-26")
    parser.add_argument("--part", type=int, default=0)
    parser.add_argument("--parts", type=int, default=1)
    parser.add_argument("--join")
    parser.add_argument("--days", type=int, default=WEEK, help="how long a life lasts")
    parser.add_argument("--cases", action="store_true", help="keep the memory behind the forecasts of the last exam")
    parser.add_argument("--island", choices=KINDS, default="near", help="see far_run.py, late_run.py")
    parser.add_argument("--conveyor", type=float, help="minutes of breeding from --learners; --seeds gives the start")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    if args.join:
        results = [life_ for path in sorted(Path(args.join).glob("*.json"))
                   for life_ in json.loads(path.read_text(encoding="utf-8"))]
    elif args.conveyor:
        results = conveyor.run(named(args.learners), numbers(args.seeds)[0], args.conveyor, args.part, args.out,
                               _life, args.days, parts=args.parts)
    else:
        learners = mixtures(args.design) if args.design else named(args.learners)
        pairs = [placed(pair, args.island) for pair in args.lives.split(",")] if args.lives else [
            (args.island, arm, change) for arm in args.arms.split(",") for change in args.changes.split(",")]
        if any(kind not in KINDS or change not in CHANGES for kind, _, change in pairs):
            raise SystemExit(f"islands are {KINDS}, changes are {CHANGES}")
        jobs = [(arm, seed, None if change == "none" else change, learner, args.cases, args.days, kind)
                for seed in numbers(args.seeds) for learner in learners for kind, arm, change in pairs]
        random.Random(len(jobs)).shuffle(jobs)  # else one machine gets the slow learner only, and all wait for it
        with multiprocessing.Pool() as pool:
            results = []
            for told in pool.imap_unordered(_life, jobs[args.part::args.parts], chunksize=1):
                results.append(told)
                print(told["learner"], told["arm"], told["change"], told["seed"],
                      told.get("failed") or [e["all"] for e in told["exams"].values()], told.get("seconds"), flush=True)
    failed = sum("failed" in r for r in results)
    print(len(results), "lives,", failed, "failed")
    Path(args.out).write_text(json.dumps(results), encoding="utf-8")


if __name__ == "__main__":
    main()
