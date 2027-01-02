"""From a rewriting that holds its gain to the agent's successor, by the rule of the generations and with nobody asked.

    python -m island.succession --state island/evolution.json --store store --commit SHA --out next.json

Called after every round of the agent's own evolution (`evolve.yml`). It does the next thing that is due:

1. nothing is on trial and a set of pieces is `ready` (`evolve.ready`): it becomes the only candidate of a generation
   and lives beside the agent on 80 islands nobody has used, first and far (the screen);
2. all lives of the screen are in the store: read once by `generation.compared`; passed, it lives again on 80 others;
3. the same after the second time: passed again, it takes the agent's place in `agent/`.

Refused, a set is never put up again, and the evolution goes on. The rule, its numbers and the judge are those of every
generation (`generation.py`); nothing here or in a formula can change them. `next.json` names the series to be started
and whether the agent was replaced.
"""

import argparse
import datetime
import json
from pathlib import Path

import agent

from . import evolve, pieces, rating, series
from .control import closed
from .generation import compared

FIRST_JUDGED = 210_001  # islands on which the program's own candidates are tried, each used once (200001 to 200032:
# the comparison of Aether_Train)
ISLANDS, EACH = 80, 16  # of one trial, and of one series
LIVES = ("learner.none,learner.body,learner.rule,learner.harm,unkept.harm,forgetful.none,aimless.none,rote.none,"
         "random.none,far.learner.none,far.forgetful.none,far.aimless.none")
PATIENCE = 36  # hours after which a series that brought nothing is started once more
NAMES = ("Vega", "Deneb", "Altair", "Capella", "Rigel", "Procyon", "Spica", "Antares", "Regulus", "Polaris", "Adhara",
         "Castor", "Pollux", "Bellatrix", "Alnilam", "Dubhe", "Merak", "Alioth", "Alkaid", "Hamal")
SCREENS = Path(__file__).with_name("generations.json")


def learner_of(name: str, base: str) -> str:
    """The agent with another set of pieces: `own.<name>.<family>.<switches>`."""
    return f"own.{name}.{evolve.bare(base)}"


def started(up: dict, base: str, labels=None) -> list[dict]:
    """What `island.yml` is asked for, a series for each `EACH` islands."""
    first, out = up["islands"][0], []
    for n, label in enumerate(up["series"]):
        if labels is None or label in labels:
            seeds = f"{first + n * EACH}-{first + (n + 1) * EACH - 1}"
            out.append({"label": label, "parts": "6",
                        "plan": f"--learners {base},{up['learner']} --lives {LIVES} --seeds {seeds}"})
    return out


def trial(state: dict, up: dict, stage: str) -> dict:
    first = state.get("next_judged", FIRST_JUDGED)
    state["next_judged"] = first + ISLANDS
    letters = "abcdefgh"[: ISLANDS // EACH]
    return up | {"stage": stage, "islands": [first, first + ISLANDS - 1],
                 "series": [f"gen{up['generation']}-own-{stage}-{letter}" for letter in letters]}


def recorded(screens: dict, up: dict, result: str | None = None) -> None:
    """One entry of `generations.json` for each trial."""
    islands = f"{up['islands'][0]}-{up['islands'][1]}"
    entry = next((one for one in screens["screens"] if one["islands"] == islands), None)
    if entry is None:
        entry = {"generation": up["generation"], "islands": islands, "series": up["series"],
                 "candidates": [{"by": up.get("by", "program"), "learner": up["learner"]}],
                 "note": f"The {up['stage']} of a rewriting the agent made of its own code ({up['id']} of "
                         "the line's state), put up by island/succession.py with nobody asked."}
        screens["screens"].append(entry)
    if result:
        entry["result"] = result


def told(verdict: dict) -> str:
    share = ", ".join(f"{name} {row['base']:.3f} to {row['new']:.3f}" for name, row in verdict["shares"].items())
    mark = ", ".join(f"{name} {row['new']} against {row['base']} of {row['islands']}"
                     for name, row in verdict["marks"].items())
    return (f"better beyond chance: {', '.join(verdict['better']) or 'nothing'}; worse: "
            f"{', '.join(verdict['worse']) or 'nothing'}; not measured: {', '.join(verdict['missing']) or 'nothing'}. "
            f"{share}. {mark}")


def replaced(up: dict, commit: str, day: str, passport: dict, history: list) -> None:
    """The successor takes the agent's place."""
    used = {row["core"] for row in history} | {*rating.NAMES.values()}  # a name is given once, also to a mixture
    core = next((name for name in NAMES if name not in used), f"Own {up['generation']}")
    extra = ["island/pieces.py", f"island/piecesets/{up['set']}.json"]
    files = [f for f in passport["code"]["files"] if not f.startswith("island/piecesets/")]
    passport |= {"generation": up["generation"], "core": core, "learner": up["learner"],
                 "code": {"commit": commit, "files": sorted({*files, *extra})}}
    history.append({"generation": up["generation"], "core": core, "learner": up["learner"], "date": day,
                    "by": "rule of the generations",
                    "note": "Found, tried and accepted without the assistant; rewritten by the program from "
                            + ("the assistant's " + evolve.bare(up["learner"]).split(".")[0] if up.get("by")
                               else "the agent before it") + "."})


def step(state: dict, screens: dict, store: dict, passport: dict, history: list, commit: str, now: str) -> dict:
    """Does what is due and changes its arguments; {"start": [series], "set": (name, pieces) or None, "replaced": bool}.
    `store`: label of a series -> its lives, for those that are kept."""
    out = {"start": [], "set": None, "replaced": False}
    base, up = passport["learner"], state.get("up")
    line = state.get("start") or base  # what this line rewrites: the agent itself, or a learner it is to become
    if up:
        missing = [label for label in up["series"] if label not in store]
        if missing:
            waited = datetime.datetime.fromisoformat(now) - datetime.datetime.fromisoformat(up["since"])
            if waited > datetime.timedelta(hours=PATIENCE) and not up.get("again"):
                state["up"] = up | {"again": True, "since": now}
                out["start"] = started(up, base, missing)
            return out
        lives = closed([life for label in up["series"] for life in store[label]])
        verdict = compared(lives, base, up["learner"])
        broken = sum("failed" in life for life in lives)
        words = f"{told(verdict)}. {len(lives)} lives, {broken} broken"
        if verdict["replaces"] and up["stage"] == "screen":
            recorded(screens, up, f"passed, to be confirmed. {words}")
            state["up"] = trial(state, up, "confirm") | {"since": now, "again": False}
            recorded(screens, state["up"])
            out["start"] = started(state["up"], base)
        elif verdict["replaces"]:
            recorded(screens, up, f"confirmed: it replaces the base. {words}")
            replaced(up, commit, now[:10], passport, history)
            state["up"], out["replaced"] = None, True
        else:
            recorded(screens, up, f"no successor. {words}")
            state["up"] = None
            for one in state["sets"]:
                if one["id"] == up["id"]:
                    one["refused"] = up["generation"]
        return out
    if state.get("base") != line:  # the agent was replaced since the last round: its rewritings begin anew
        return out
    able = [one for one in state["sets"] if evolve.ready(one, state.get("ground", "law")) and "refused" not in one]
    if not able:
        return out
    one = max(able, key=evolve.worth)
    generation = 1 + max([passport["generation"], *(row["generation"] for row in screens["screens"])])
    name = f"own{generation}"
    up = {"id": one["id"], "generation": generation, "set": name, "learner": learner_of(f"{name}-0", line)}
    if state.get("start"):
        up["by"] = "assistant and program"
    state["up"] = trial(state, up, "screen") | {"since": now, "again": False}
    recorded(screens, state["up"])
    out["set"], out["start"] = (name, one["pieces"]), started(state["up"], base)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--state", default="island/evolution.json")
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--commit", required=True, help="the code that the lives were lived with")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    state = evolve.read(args.state)
    screens = json.loads(SCREENS.read_text(encoding="utf-8"))
    passport, history = (json.loads((agent.HOME / f).read_text(encoding="utf-8")) for f in (
        "passport.json", "history.json"))
    asked, store = set((state.get("up") or {}).get("series", ())), {}
    for path in sorted(args.store.glob("gen*-own-*/lives.json.gz")):
        label = path.parent.name.rpartition("-")[0]
        if label in asked:
            store[label] = series.read(path)
    now = datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")
    made = step(state, screens, store, passport, history, args.commit, now)
    if made["set"]:
        name, own = made["set"]
        pieces.SETS.mkdir(exist_ok=True)
        (pieces.SETS / f"{name}.json").write_text(json.dumps({"pieces": [own]}, indent=1) + "\n", encoding="utf-8")
    evolve.write(state, args.state)
    SCREENS.write_text(json.dumps(screens, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if made["replaced"]:
        for name, held in (("passport.json", passport), ("history.json", history)):
            (agent.HOME / name).write_text(json.dumps(held, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    Path(args.out).write_text(json.dumps({"start": made["start"], "replaced": made["replaced"]}), encoding="utf-8")
    print(json.dumps({"up": state.get("up"), "start": [one["label"] for one in made["start"]],
                      "replaced": made["replaced"]}, indent=1))


if __name__ == "__main__":
    main()
