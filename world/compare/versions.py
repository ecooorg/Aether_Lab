"""Champion against challenger, by the rules of the evaluation protocol, section 4.

    prepare  reads the pack and the promise, writes one bundle      (may read private data, loads no agent code)
    run      teaches and examines both versions for one seed        (loads agent code; no secret, no network)
    mark     judges all sheets and fills in the promise             (may read private data, loads no agent code)

What the exam set hides never enters ``run``: its bundle holds only the terms that may be told.
"""

from __future__ import annotations

import argparse
import json
import math
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from world.compare.exam import PART, entries_of, mark, sit
from world.formats import check
from world.pack.load import EXTRA, SHOWN, Entry, load
from world.session.halves import load as load_half
from world.session.run import session

SIDES = ("champion", "challenger")
GOALS, QUESTIONS = 1000, 1000
LEAST_GAIN, MOST_FALSE = 0.05, 0.02


def store(path: Path, entries: Sequence[Entry], most: int | None = None) -> None:
    rows = ({"id": e.id, "use": e.use, "family": e.family, "terms": e.terms[:most]} for e in entries)
    path.write_text("".join(json.dumps(row, separators=(",", ":")) + "\n" for row in rows), encoding="utf-8")


def fetch(path: Path) -> list[Entry]:
    rows = (json.loads(line) for line in path.read_text(encoding="utf-8").splitlines())
    return [Entry(row["id"], row["use"], row["family"], tuple(row["terms"])) for row in rows]


def prepare(promise: dict, pack: Path, out: Path) -> None:
    check(promise, "comparison")
    if promise["pairs"] or promise["verdict"] is not None:
        raise SystemExit("this comparison was run already")
    out.mkdir(parents=True)
    (out / "promise.json").write_text(json.dumps(promise, sort_keys=True), encoding="utf-8")
    (out / "NOTICE.txt").write_bytes((pack / "NOTICE.txt").read_bytes())
    store(out / "practice.jsonl", list(load(pack, "practice", uses=["practice"]).values()))
    store(out / "exam.jsonl", entries_of(pack, promise["set"]), SHOWN + EXTRA)


def live(genesis: Path, reverse: Path, memories: tuple[Path | None, Path | None], practice: Sequence[Entry],
         examined: Sequence[Entry], *, seed: int, sessions: int, budget: int, work: Path) -> dict[str, Any]:
    """One version of the whole agent: learns for some sessions, saving its memory in between, then sits the exam."""
    folders = dict(zip(("genesis", "reverse"), (genesis, reverse), strict=True))
    now = dict(zip(("genesis", "reverse"), memories, strict=True))
    totals = []
    for number in range(1, sessions + 1):
        halves = {half: load_half(half, folder, now[half], 1000 * seed + number) for half, folder in folders.items()}
        done = session(halves["genesis"], halves["reverse"], practice, number=number, budget=budget, goals=GOALS,
                       questions=QUESTIONS)
        totals.append(done.totals)
        for half, one in halves.items():
            now[half] = work / f"{half}-{number}"
            now[half].mkdir(parents=True)
            one.save(now[half])
    halves = [load_half(half, folder, now[half], 1000 * seed) for half, folder in folders.items()]
    return {"sheet": sit(*halves, examined, budget=budget, questions=QUESTIONS), "sessions": totals}


def run(bundle: Path, folders: Mapping[str, Mapping[str, Path]], seed: int, kinds: Sequence[str], out: Path) -> None:
    """``folders[side][half]`` is the version to use; memory lies inside it."""
    promise = json.loads((bundle / "promise.json").read_text(encoding="utf-8"))
    if seed not in promise["seeds"]:
        raise SystemExit(f"seed {seed} was not promised")
    practice, examined = fetch(bundle / "practice.jsonl"), fetch(bundle / "exam.jsonl")
    sheets = {}
    for kind in kinds:
        for side in SIDES:
            pair = folders[side]["genesis"], folders[side]["reverse"]
            # both sides start from the memory of the champions, or both from nothing
            old = [folders["champion"][half] / "memory" for half in ("genesis", "reverse")]
            memories = (None, None) if kind == "empty" else (old[0], old[1])
            sheets[f"{kind}/{side}"] = live(
                *pair, memories, practice, examined, seed=seed, sessions=promise["sessions"], budget=promise["budget"],
                work=out / "work" / kind / side)
    (out / f"sheets-{seed}.json").write_text(json.dumps(sheets, sort_keys=True), encoding="utf-8")


def value(outcome: Mapping[str, Any], measure: str) -> float:
    if measure == "matches":
        return outcome["matches"]
    if measure == "forecast_skill":
        return round(1 - outcome["forecast_error"] / outcome["reference_error"], 4)
    if measure == "false_share":
        return outcome["false_share"]
    raise SystemExit(f"{measure} cannot be measured by an exam")


def judge_pairs(promise: Mapping[str, Any], pairs: Sequence[Mapping[str, Any]], errors: Mapping[str, float]) -> str:
    """``won`` or ``lost`` by the fixed rules; ``errors`` holds the mean paired error for every kind of memory."""
    better = -1 if promise["measure"] == "false_share" else 1
    kinds = sorted({pair["memory"] for pair in pairs})
    gains = {kind: [better * (p["challenger"] - p["champion"]) for p in pairs if p["memory"] == kind] for kind in kinds}
    false = sum(p["challenger_false_share"] - p["champion_false_share"] for p in pairs) / len(pairs)
    if any(sum(gain) < 0 for gain in gains.values()) or false > MOST_FALSE:
        return "lost"
    for kind in kinds:
        mean = sum(gains[kind]) / len(gains[kind])
        base = sum(p["champion"] for p in pairs if p["memory"] == kind) / len(gains[kind])
        if min(gains[kind]) <= 0:
            continue
        if promise["measure"] != "matches" or (mean >= LEAST_GAIN * base and mean >= 2 * errors[kind]):
            return "won"
    return "lost"


def finish(promise: dict, sheets: Mapping[int, Mapping[str, Any]], entries: Sequence[Entry]) -> tuple[dict, dict]:
    """The filled-in record and more numbers for the reader."""
    if sorted(sheets) != sorted(promise["seeds"]):
        raise SystemExit("not every promised seed has a result")
    pairs, details, apart = [], [], {}
    for seed in promise["seeds"]:
        for kind in ("champion", "empty"):
            if f"{kind}/champion" not in sheets[seed]:
                continue
            marks = {side: mark(sheets[seed][f"{kind}/{side}"]["sheet"], entries) for side in SIDES}
            pairs.append({
                "seed": seed, "memory": kind,
                **{side: value(marks[side], promise["measure"]) for side in SIDES},
                **{f"{side}_false_share": marks[side]["false_share"] for side in SIDES},
                **{f"{side}_steps": marks[side]["steps"] for side in SIDES},
            })
            one, two = (marks[side].pop("matched") for side in SIDES)
            apart.setdefault(kind, []).append(math.sqrt(sum(one[name] != two[name] for name in one)))
            details.append({"seed": seed, "memory": kind, **marks})
    errors = {kind: sum(all_) / len(all_) for kind, all_ in apart.items()}
    record = {**promise, "pairs": pairs, "verdict": judge_pairs(promise, pairs, errors)}
    check(record, "comparison")
    return record, {"paired_error": errors, "marks": details}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("action", choices=("prepare", "run", "mark"))
    for name in ("promise", "pack", "bundle", "out", "champion-genesis", "champion-reverse", "challenger-genesis",
                 "challenger-reverse"):
        parser.add_argument(f"--{name}", type=Path)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--memory", default="champion,empty", help="kinds of memory to start from")
    args = parser.parse_args()
    if args.action == "prepare":
        prepare(json.loads(args.promise.read_text(encoding="utf-8")), args.pack, args.out)
    elif args.action == "run":
        folders = {side: {half: getattr(args, f"{side}_{half}") for half in ("genesis", "reverse")} for side in SIDES}
        run(args.bundle, folders, args.seed, args.memory.split(","), args.out)
    else:
        promise = json.loads((args.bundle / "promise.json").read_text(encoding="utf-8"))
        sheets = {int(path.stem.split("-")[1]): json.loads(path.read_text(encoding="utf-8"))
                  for path in args.out.rglob("sheets-*.json")}
        assert promise["set"] in PART
        record, more = finish(promise, sheets, entries_of(args.pack, promise["set"]))
        print("RECORD " + json.dumps(record, sort_keys=True))
        print("DETAILS " + json.dumps(more, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
