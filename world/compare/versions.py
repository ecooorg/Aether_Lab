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

from world.checker.planted import frozen
from world.compare.exam import PART, entries_of, mark, sit
from world.formats import check
from world.language import read, size
from world.pack.load import EXTRA, SHOWN, Entry, load, version_of
from world.session.halves import Answer, View
from world.session.halves import load as load_half
from world.session.run import session
from world.session.tools import Meter, Tools

SIDES = ("champion", "challenger")
GOALS, QUESTIONS = 1000, 1000
LEAST_GAIN, MOST_FALSE, MOST_STEPS = 0.01, 0.02, 0.8  # one percent: the Owner's decision of 2026-12-26
RIGHT_PER_WRONG = 2


def store(path: Path, entries: Sequence[Entry], most: int | None = None) -> None:
    rows = ({"id": e.id, "use": e.use, "family": e.family, "terms": e.terms[:most]} for e in entries)
    path.write_text("".join(json.dumps(row, separators=(",", ":")) + "\n" for row in rows), encoding="utf-8")


def fetch(path: Path) -> list[Entry]:
    rows = (json.loads(line) for line in path.read_text(encoding="utf-8").splitlines())
    return [Entry(row["id"], row["use"], row["family"], tuple(row["terms"])) for row in rows]


def cases_of(planted: Path | None, pack: Path) -> list[dict[str, Any]]:
    """The planted cases, in a fixed order. They are sequences of the encyclopedia; the ladder has none."""
    if planted is None or version_of(pack) in ("3", "4"):
        return []
    return sorted(frozen(planted), key=lambda case: (case["sequence"], case["program"]))


def doubts(reverse: Any, cases: Sequence[Mapping[str, Any]], budget: int) -> list[bool]:
    """Which of the planted answers the Critic doubts. It is not told that they are planted."""
    views = {row["id"]: View(row["id"], row["family"], tuple(row["terms"])) for row in cases}
    reverse.forecast(list(views.values()), Tools(Meter(budget), "explorer", budget // 20))
    tools, told = Tools(Meter(budget), "critic", 0), []
    for row in cases:  # one by one, as a sequence may have two planted programs
        program = read(row["program"])
        doubt = reverse.criticise([Answer(row["id"], program, size(program))], views, tools)
        told.append(bool(doubt) and doubt[0].doubted)
    return told


def prepare(promise: dict, pack: Path, out: Path, planted: Path | None = None) -> None:
    check(promise, "comparison")
    if ("without" in promise) != (promise["champion"] == promise["challenger"]):
        raise SystemExit("a comparison is either of two versions or of one version with something switched off")
    if promise["pairs"] or promise["verdict"] is not None:
        raise SystemExit("this comparison was run already")
    out.mkdir(parents=True)
    (out / "promise.json").write_text(json.dumps(promise, sort_keys=True), encoding="utf-8")
    (out / "NOTICE.txt").write_bytes((pack / "NOTICE.txt").read_bytes())
    if version_of(pack) != promise["world"]["pack"]:
        raise SystemExit("the promise names another pack")
    known = load(pack, "practice", uses=["practice", "probe"])
    cases = cases_of(planted, pack)
    held = {case["sequence"] for case in cases}  # a planted sequence is not practised before
    store(out / "practice.jsonl", [e for e in known.values() if e.use == "practice" and e.id not in held])
    rows = [{"id": c["sequence"], "family": known[c["sequence"]].family, "program": c["program"],
             "terms": known[c["sequence"]].terms[:SHOWN]} for c in cases]
    (out / "planted.json").write_text(json.dumps(rows), encoding="utf-8")
    store(out / "exam.jsonl", entries_of(pack, promise["set"]), SHOWN + EXTRA)


def live(genesis: Path, reverse: Path, memories: tuple[Path | None, Path | None], practice: Sequence[Entry],
         examined: Sequence[Entry], *, seed: int, sessions: int, budget: int, work: Path,
         without: Mapping[str, Sequence[str]], planted: Sequence[Mapping[str, Any]] = ()) -> dict[str, Any]:
    """One version of the whole agent: learns for some sessions, saving its memory in between, then sits the exam."""
    folders = dict(zip(("genesis", "reverse"), (genesis, reverse), strict=True))
    now = dict(zip(("genesis", "reverse"), memories, strict=True))
    totals = []
    for number in range(1, sessions + 1):
        halves = {half: load_half(half, folder, now[half], 1000 * seed + number, without.get(half, ()))
                  for half, folder in folders.items()}
        done = session(halves["genesis"], halves["reverse"], practice, number=number, budget=budget, goals=GOALS,
                       questions=QUESTIONS)
        totals.append(done.totals)
        for half, one in halves.items():
            now[half] = work / f"{half}-{number}"
            now[half].mkdir(parents=True)
            one.save(now[half])
    halves = [load_half(half, folder, now[half], 1000 * seed, without.get(half, ()))
              for half, folder in folders.items()]
    sheet = sit(*halves, examined, budget=budget, questions=QUESTIONS)
    critic = load_half("reverse", reverse, now["reverse"], 1000 * seed, without.get("reverse", ()))
    return {"sheet": sheet, "sessions": totals, "doubted": doubts(critic, planted, budget) if planted else []}


def run(bundle: Path, folders: Mapping[str, Mapping[str, Path]], seed: int, kinds: Sequence[str], out: Path,
        half: str) -> None:
    """``folders[side][half]`` is the version to use; memory lies inside it. ``half`` is the one that is tested."""
    promise = json.loads((bundle / "promise.json").read_text(encoding="utf-8"))
    if seed not in promise["seeds"]:
        raise SystemExit(f"seed {seed} was not promised")
    practice, examined = fetch(bundle / "practice.jsonl"), fetch(bundle / "exam.jsonl")
    planted = json.loads((bundle / "planted.json").read_text(encoding="utf-8"))
    sheets = {}
    for kind in kinds:
        for side in SIDES:
            pair = folders[side]["genesis"], folders[side]["reverse"]
            # both sides start from the memory of the champions, or both from nothing
            old = [folders["champion"][half] / "memory" for half in ("genesis", "reverse")]
            memories = (None, None) if kind == "empty" else (old[0], old[1])
            sheets[f"{kind}/{side}"] = live(
                *pair, memories, practice, examined, seed=seed, sessions=promise["sessions"], budget=promise["budget"],
                work=out / "work" / kind / side,
                without={half: promise.get("without", ())} if side == "champion" else {},
                planted=planted)
    (out / f"sheets-{seed}.json").write_text(json.dumps(sheets, sort_keys=True), encoding="utf-8")


def value(outcome: Mapping[str, Any], measure: str) -> float:
    if measure == "matches":
        return outcome["matches"]
    if measure == "forecast_skill":
        return round(1 - outcome["forecast_error"] / outcome["reference_error"], 4)
    if measure == "false_share":
        return outcome["false_share"]
    raise SystemExit(f"{measure} cannot be measured by an exam")


def guesses_too_much(promise: Mapping[str, Any], pairs: Sequence[Mapping[str, Any]], false_more: float) -> bool:
    """Whether the version bought its gain with too many wrong answers.

    A false share that rose by at most ``MOST_FALSE`` passes. A larger rise passes only when the version answers more
    and its new right answers are at least ``RIGHT_PER_WRONG`` times its new wrong ones (decision of 2026-12-27).
    """
    if false_more <= MOST_FALSE:
        return False
    if promise["measure"] != "matches" or any(pair[f"{side}_false_share"] >= 1 for pair in pairs for side in SIDES):
        return True

    def wrong(pair: Mapping[str, Any], side: str) -> float:
        share = pair[f"{side}_false_share"]
        return pair[side] * share / (1 - share)

    right = sum(pair["challenger"] - pair["champion"] for pair in pairs)
    more_wrong = sum(wrong(pair, "challenger") - wrong(pair, "champion") for pair in pairs)
    return right <= 0 or right < RIGHT_PER_WRONG * more_wrong


def judge_pairs(promise: Mapping[str, Any], pairs: Sequence[Mapping[str, Any]], errors: Mapping[str, float],
                kept: Mapping[str, float], matches: Mapping[str, float]) -> str:
    """``won`` or ``lost`` by the fixed rules.

    For every kind of memory ``errors`` holds the mean paired error, ``kept`` the mean change in matches
    and ``matches`` the mean number of the champion's.
    """
    better = -1 if promise["measure"] == "false_share" else 1
    kinds = sorted({pair["memory"] for pair in pairs})
    gains = {kind: [better * (p["challenger"] - p["champion"]) for p in pairs if p["memory"] == kind] for kind in kinds}
    false = sum(p["challenger_false_share"] - p["champion_false_share"] for p in pairs) / len(pairs)
    # better forecasts cost steps: a loss of matches below the paired error cannot be told from chance;
    # who withholds doubtful answers loses some right ones, as many as were promised beforehand
    allowed = errors if promise["measure"] == "forecast_skill" else {
        kind: promise.get("may_lose", 0) * matches[kind] for kind in kinds}
    lost = any(kept[kind] < -allowed[kind] for kind in kinds)
    if any(sum(gain) < 0 for gain in gains.values()) or lost or guesses_too_much(promise, pairs, false):
        return "lost"
    steps = [sum(p[f"{side}_steps"] for p in pairs) for side in SIDES]
    if steps[1] <= MOST_STEPS * steps[0]:
        return "won"
    for kind in kinds:
        mean = sum(gains[kind]) / len(gains[kind])
        base = sum(p["champion"] for p in pairs if p["memory"] == kind) / len(gains[kind])
        if min(gains[kind]) <= 0:
            continue
        if promise["measure"] != "matches" or (mean >= LEAST_GAIN * base and mean >= errors[kind]):
            return "won"
    return "lost"


def finish(promise: dict, sheets: Mapping[int, Mapping[str, Any]], entries: Sequence[Entry],
           planted: Sequence[Mapping[str, Any]] = ()) -> tuple[dict, dict]:
    """The filled-in record and more numbers for the reader."""
    if sorted(sheets) != sorted(promise["seeds"]):
        raise SystemExit("not every promised seed has a result")
    pairs, details, apart, change, before = [], [], {}, {}, {}
    for seed in promise["seeds"]:
        for kind in ("champion", "empty"):
            if f"{kind}/champion" not in sheets[seed]:
                continue
            marks = {side: mark(sheets[seed][f"{kind}/{side}"]["sheet"], entries) for side in SIDES}
            for side in SIDES if planted else ():
                order = sorted(planted, key=lambda case: (case["sequence"], case["program"]))  # as in prepare
                told = list(zip(order, sheets[seed][f"{kind}/{side}"]["doubted"], strict=True))
                for name, wrong in (("doubted_wrong", True), ("doubted_right", False)):
                    group = [doubted for case, doubted in told if (case["first_wrong"] is not None) == wrong]
                    marks[side][name] = round(sum(group) / len(group), 4)
            pairs.append({
                "seed": seed, "memory": kind,
                **{side: value(marks[side], promise["measure"]) for side in SIDES},
                **{f"{side}_false_share": marks[side]["false_share"] for side in SIDES},
                **{f"{side}_steps": marks[side]["steps"] for side in SIDES},
            })
            one, two = (marks[side].pop("matched") for side in SIDES)
            apart.setdefault(kind, []).append(math.sqrt(sum(one[name] != two[name] for name in one)))
            change.setdefault(kind, []).append(marks["challenger"]["matches"] - marks["champion"]["matches"])
            before.setdefault(kind, []).append(marks["champion"]["matches"])
            details.append({"seed": seed, "memory": kind, **marks})
    errors, kept, matches = (
        {kind: sum(all_) / len(all_) for kind, all_ in one.items()} for one in (apart, change, before))
    record = {**promise, "pairs": pairs, "verdict": judge_pairs(promise, pairs, errors, kept, matches)}
    check(record, "comparison")
    return record, {"paired_error": errors, "more_matches": kept, "marks": details}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("action", choices=("prepare", "run", "mark"))
    for name in ("promise", "pack", "planted", "bundle", "out", "champion-genesis", "champion-reverse",
                 "challenger-genesis", "challenger-reverse"):
        parser.add_argument(f"--{name}", type=Path)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--half", choices=("genesis", "reverse"), help="the half that is tested")
    parser.add_argument("--memory", default="champion,empty", help="kinds of memory to start from")
    args = parser.parse_args()
    if args.action == "prepare":
        prepare(json.loads(args.promise.read_text(encoding="utf-8")), args.pack, args.out, args.planted)
    elif args.action == "run":
        folders = {side: {half: getattr(args, f"{side}_{half}") for half in ("genesis", "reverse")} for side in SIDES}
        run(args.bundle, folders, args.seed, args.memory.split(","), args.out, args.half)
    else:
        promise = json.loads((args.bundle / "promise.json").read_text(encoding="utf-8"))
        sheets = {int(path.stem.split("-")[1]): json.loads(path.read_text(encoding="utf-8"))
                  for path in args.out.rglob("sheets-*.json")}
        assert promise["set"] in PART
        cases = cases_of(args.planted, args.pack)
        record, more = finish(promise, sheets, entries_of(args.pack, promise["set"]), cases)
        print("RECORD " + json.dumps(record, sort_keys=True))
        print("DETAILS " + json.dumps(more, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
