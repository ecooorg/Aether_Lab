"""The agent's own evolution: it rewrites pieces of its code, tries them and keeps what helps, round after round.

    python -m island.evolve plan --state island/evolution.json --out round.json
    python -m island.evolve live --round round.json --part 0 --parts 6 --out lives-0.json
    python -m island.evolve keep --state island/evolution.json --round round.json --lives parts

One round (workflow `evolve.yml`, which starts the next itself) has two waves on every machine, and what is plainly
worse in the first is not lived in the second. New practice islands are lived up to the step before
their law changes (`moments.py`); from there the present code, the best rewritten ones so far and new ones go on side by
side; those that did well before live once more without the change. What each gained over the present code on the same
island is added to what it gained before, so a lucky one is found out when it is asked again. No person and no model
takes part: new pieces come from changes drawn by chance in those that have done best.

It decides nothing about the agent. A set of pieces that holds its gain on enough practice islands is `ready`: it is put
up as a candidate of a generation, on islands nobody has used, by the rule of `generation.py` (`succession.py`). Neither
the judge nor the worlds can be reached from a formula. When the agent is replaced, its rewritings begin anew from it.

There may be several lines, each with a state of its own: `evolution.json` starts from the agent of the passport and
practises on changed laws; a state that names a `start` rewrites that learner instead, and `ground` is what it
practises on (`moments.GROUNDS`).
"""

import argparse
import datetime
import json
import math
import multiprocessing
import random
from pathlib import Path

from agent import passport

from . import pieces
from .moments import GROUNDS, grown, went_on

FIRST = 300_001  # practice islands of the rounds, never used for anything else
ISLANDS, TRIES, AGAIN = 48, 28, 7  # islands a round, sets tried, and how many of those were tried before
FAR_TRIES = 20  # a try on the far island begins at birth and takes twice as long
WAVES, POOR = 2, -0.015  # a new set that gained no more than this on a machine's first islands is not lived on its next
HELPS = 0.005  # a mean gain above this counts as help when it is learned which places are worth rewriting
LEAST_SECONDS, SLOW = 240, 3.0  # a life that takes longer than this and so many times the present one is broken off
PRIOR = 24  # a gain counts as if so many islands without any had been lived too
READY_ISLANDS, READY = 96, 3.0  # islands lived, and standard errors of the gain over nothing, to be put up
LARGE = 0.33  # a gain smaller than this share of its spread from island to island would mostly be missed by the rule of
# the generations on its 80 islands: it is not put up yet, but its children build on it
HARM = -1.5  # standard errors of the loss in lives whose law never changed that are still borne


def fresh_state() -> dict:
    return {"schema": "aether-evolution@1", "round": 0, "next_island": FIRST, "rounds": [], "sets": []}


def bare(learner: str) -> str:
    """The family and switches of an agent, without the pieces it rewrote."""
    return learner.split(".", 2)[2] if learner.startswith("own.") else learner


def asking(learner: str) -> str:
    """The same agent as one whose pieces can be exchanged."""
    return learner if learner.startswith("own.") else f"own.present-0.{learner}"


def own_pieces(learner: str) -> dict:
    """The pieces that an agent has rewritten already."""
    name = asking(learner).split(".")[1]
    return {} if name == "present-0" else pieces.load(name)


def places_of(learner: str, sets: list[dict]) -> dict:
    """The places that this agent has -> how often each is rewritten: more often where changes have helped."""
    roams, out = bare(learner).startswith("pathfinder."), {}
    for place in pieces.SIGNS:
        if roams or place not in pieces.ROAMING:
            there = [one for one in sets if place in one["pieces"] and one["gain_islands"]]
            helped = sum(one["gain"] / one["gain_islands"] > HELPS for one in there)
            out[place] = (1 + helped) / (3 + len(there))
    return out


def since(state: dict, base: str) -> dict:
    """The state for this agent: what was measured beside another one says nothing about it."""
    return state if state.get("base") == base else state | {"base": base, "sets": []}


def worth(one: dict) -> float:
    """The mean gain, drawn towards nothing while few islands speak for it, less what it costs where nothing changed."""
    return one["gain"] / (one["gain_islands"] + PRIOR) + min(0.0, one["still"] / (one["still_islands"] + PRIOR))


def sureness(one: dict, what: str) -> float:
    """The mean of a gain in its standard errors."""
    n = one[what + "_islands"]
    if n < 2:
        return 0.0
    spread = max(1e-9, (one[what + "_squares"] - one[what] ** 2 / n) / (n - 1))
    return one[what] / n / math.sqrt(spread / n)


def ready(one: dict, ground: str = "law") -> bool:
    sure = sureness(one, "gain")
    if one["gain_islands"] < READY_ISLANDS or sure < READY or sure < LARGE * math.sqrt(one["gain_islands"]):
        return False
    return ground == "far" or (one["still_islands"] >= READY_ISLANDS * 2 // 3 and sureness(one, "still") >= HARM)


def planned(state: dict, base: str) -> dict:
    """The next round: its islands and the sets to be tried, those tried before first."""
    state, own = since(state, base), own_pieces(base)
    places = places_of(base, state["sets"])
    number = state["round"] + 1
    dice = random.Random(f"round {number}")
    best = sorted(state["sets"], key=lambda one: (-worth(one), one["id"]))
    asked = [one for one in best if worth(one) > 0][:AGAIN]
    parents = [one["pieces"] for one in asked]
    known = {pieces.likeness(own), *(pieces.likeness(one["pieces"]) for one in best)}  # nothing under two names
    tried = [{"id": one["id"], "pieces": one["pieces"], "still": True} for one in asked]
    while len(tried) < (FAR_TRIES if state.get("ground") == "far" else TRIES):
        # the better a parent, the more children; now and then from the present code, so that no line shuts out the rest
        start = not parents or dice.random() < 0.3
        parent = own if start else parents[min(dice.randrange(len(parents)) for _ in "ab")]
        made = pieces.changed(parent, dice, parents, places)
        for _ in range(dice.choice((0, 0, 1))):
            made = pieces.changed(made, dice, parents, places)
        like = pieces.likeness(made)
        if like not in known and not pieces.faults(made):
            known.add(like)
            tried.append({"id": f"{number}-{len(tried)}", "pieces": made})
    first = state["next_island"]
    return {"round": number, "base": base, "ground": state.get("ground", "law"),
            "islands": [first, first + ISLANDS - 1],
            "sets": [{"id": "present", "pieces": own, "still": True}, *tried]}


def _island(job) -> list[dict]:
    seed, sets, learner, ground = job
    ways = GROUNDS[ground]
    try:
        moment = grown(seed, learner, ground)
    except Exception as fault:
        return [{"id": "present", "seed": seed, "failed": repr(fault)}]
    out, limit = [], math.inf
    for one in sets:  # the present code comes first: how long it takes here sets the limit for the others
        for change in ways if one.get("still") else ways[:1]:
            try:
                out.append(went_on(moment, one["pieces"], change, limit=limit) | {"id": one["id"]})
                if one["id"] == "present" and change == ways[0]:
                    limit = max(LEAST_SECONDS, SLOW * out[-1]["seconds"])
            except Exception as fault:  # a piece that breaks a life loses it, and nothing else
                out.append({"id": one["id"], "seed": seed, "change": change, "failed": repr(fault)})
    return out


def survivors(sets: list[dict], lives: list[dict], ground: str) -> list[dict]:
    """After the first wave: what was tried in earlier rounds goes on, a new set only if it is not plainly worse here
    and if it changed anything at all."""
    told, out = gained(lives, ground), []
    for one in sets:
        gains = told.get(one["id"], {}).get("gain", [])
        if one.get("still") or (gains and any(gains) and sum(gains) / len(gains) > POOR):
            out.append(one)
    return out


def gained(lives: list[dict], ground: str = "law") -> dict:
    """id -> {"gain" (the law changed) or "still" (it did not): [gain over the present code, one for each island]}"""
    of = {(one["id"], one["seed"], one["change"]): sum(one["exams"].values()) / len(one["exams"])
          for one in lives if "failed" not in one}
    out: dict = {}
    for (name, seed, change), share in of.items():
        if name != "present" and ("present", seed, change) in of:
            gains = out.setdefault(name, {"gain": [], "still": []})
            gains["gain" if change == GROUNDS[ground][0] else "still"].append(share - of["present", seed, change])
    return out


def kept(state: dict, made: dict, lives: list[dict], day: str | None = None) -> dict:
    """The state after a round. A set that broke a life is dropped: it could do so again."""
    if made["round"] != state["round"] + 1:
        raise ValueError(f"round {made['round']} does not follow round {state['round']}")
    told = gained(lives, made.get("ground", "law"))
    broken = {one["id"] for one in lives if "failed" in one}
    if not told:
        raise ValueError("a round without a single comparison")
    state = since(state, made["base"]) if "base" in made else state
    sets = {one["id"]: dict(one) for one in state["sets"]}
    for one in made["sets"]:
        name = one["id"]
        if name in broken or name not in told:
            if name in broken:
                sets.pop(name, None)
            continue
        own = sets.setdefault(name, {"id": name, "pieces": one["pieces"]} | {
            what + part: 0 for what in ("gain", "still") for part in ("", "_squares", "_islands")})
        for what, gains in told[name].items():
            own[what + "_islands"] += len(gains)
            own[what] = round(own[what] + sum(gains), 6)
            own[what + "_squares"] = round(own[what + "_squares"] + sum(gain * gain for gain in gains), 6)
    state = state | {"round": made["round"], "next_island": made["islands"][1] + 1, "sets": list(sets.values())}
    return state | {"rounds": [*state.get("rounds", []), summary(state, made, lives, day)]}


def summary(state: dict, made: dict, lives: list[dict], day: str | None) -> dict:
    """What a round came to, in one line: for the Owner's page and for reading how the gain grows."""
    before = {one["id"] for one in state["sets"] if one["gain_islands"] > ISLANDS}
    best = max(state["sets"], key=worth, default=None)
    return {"round": made["round"], "day": day, "base": made.get("base"), "lives": len(lives),
            "new": sum(one["id"] != "present" and one["id"] not in before for one in made["sets"]),
            "best": best and {"id": best["id"], "gain": round(best["gain"] / max(1, best["gain_islands"]), 4),
                              "islands": best["gain_islands"], "errors": round(sureness(best, "gain"), 2)},
            "ready": sum(ready(one, made.get("ground", "law")) for one in state["sets"])}


def report(state: dict, count: int = 8) -> str:
    out = [f"round {state['round']}, {len(state['sets'])} sets tried",
           "| Set | Islands | Gain (in errors) | Gain where no law changed | Ready | Pieces |",
           "|---|---|---|---|---|---|"]
    for one in sorted(state["sets"], key=lambda one: -worth(one))[:count]:
        n, m = max(1, one["gain_islands"]), max(1, one["still_islands"])
        able = "yes" if ready(one, state.get("ground", "law")) else ""
        out.append(f"| {one['id']} | {one['gain_islands']} | {one['gain'] / n:+.3f} ({sureness(one, 'gain'):+.1f}) | "
                   f"{one['still'] / m:+.3f} ({sureness(one, 'still'):+.1f}) | {able} | "
                   f"`{json.dumps(one['pieces'])}` |")
    return "\n".join(out)


def read(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8")) if Path(path).exists() else fresh_state()


def write(state: dict, path: str) -> None:
    """One line for each round and set, so that a round can be read in the history of the file."""
    text = json.dumps({key: value for key, value in state.items() if key not in ("rounds", "sets")}, indent=1)[:-2]
    for name in ("rounds", "sets"):
        rows = ",\n  ".join(json.dumps(one) for one in state.get(name, []))
        text += f',\n "{name}": [\n  {rows}\n ]'
    Path(path).write_text(text + "\n}\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("what", choices=("plan", "live", "keep", "report"))
    parser.add_argument("--state", default="island/evolution.json")
    parser.add_argument("--round")
    parser.add_argument("--lives", help="the folder with the shares of all machines")
    parser.add_argument("--part", type=int, default=0)
    parser.add_argument("--parts", type=int, default=1)
    parser.add_argument("--out")
    args = parser.parse_args()
    if args.what == "report":
        print(report(read(args.state)))
    elif args.what == "plan":
        state = read(args.state)
        made = planned(state, state.get("start") or passport()["learner"])
        Path(args.out).write_text(json.dumps(made, indent=1) + "\n", encoding="utf-8")
    elif args.what == "live":
        made = read(args.round)
        first, last = made["islands"]
        ground, sets, out = made.get("ground", "law"), made["sets"], []
        mine = list(range(first, last + 1))[args.part::args.parts]
        wave = math.ceil(len(mine) / WAVES)
        with multiprocessing.Pool() as pool:
            for start in range(0, len(mine), wave):
                jobs = [(seed, sets, asking(made["base"]), ground) for seed in mine[start:start + wave]]
                for told in pool.imap_unordered(_island, jobs, chunksize=1):
                    out += told
                    failed = sum("failed" in one for one in told)
                    print(told[0]["seed"], len(told), "lives,", failed, "failed", flush=True)
                    Path(args.out).write_text(json.dumps(out), encoding="utf-8")  # kept if time runs out
                sets = survivors(sets, out, ground)
                print(len(sets), "sets go on", flush=True)
    else:
        lives = [one for path in sorted(Path(args.lives).glob("*.json"))
                 for one in json.loads(path.read_text(encoding="utf-8"))]
        day = datetime.datetime.now(datetime.UTC).date().isoformat()
        state = kept(read(args.state), read(args.round), lives, day)
        write(state, args.state)
        print(report(state))


if __name__ == "__main__":
    main()
