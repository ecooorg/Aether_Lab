"""Trial of step 03.17: a small open model proposes programs and the world checks each of them.

Outside work: nothing here enters the agent and no number here is the agent's. The rows are the first
ones of the development probe (practice split only). Only counts and positions in that order are
printed, never a row. The model process loads no agent code and runs without secrets and network.
"""

from __future__ import annotations

import argparse
import json
import random
import time
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path

from world.language.engine import evaluate
from world.language.reader import ProgramError, read
from world.pack.load import EXTRA, SHOWN, load

PROBE_SEED = 20261227  # the split of the development probe
# example programs of the language with the first terms they need
EXAMPLES = (
    ("(add (mul 2 n) 1)", ()),
    ("(mul n n)", ()),
    ("(if n (if (sub n 1) (add (a 1) (a 2)) (first 1)) (first 0))", (1, 3)),
    ("(if n (add (mul 2 (a 1)) 1) (first 0))", (0,)),
    ("(if n (mul n (a 1)) (first 0))", (1,)),
    ("(sum n)", ()),
    ("(if (mod n 2) (add n 1) (mul 2 n))", ()),
    ("(loop (add s (mul i i)) n 0)", ()),
    ("(if n (if (sub n 1) (add (a 1) (mul 2 (a 2))) (first 1)) (first 0))", (1, 1)),
)
# the grammar lets the model write only texts of the language (loop bodies are checked by the reader)
GRAMMAR = r"""
root ::= " " expr "\n"
expr ::= "0" | "1" | "2" | "n" | "s" | "i" | "(a " [1-6] ")" | "(first " [0-5] ")" | "(" op2 " " expr " " expr ")" | "(if " expr " " expr " " expr ")" | "(" one " " expr ")" | "(loop " expr " " expr " " expr ")"
op2 ::= "add" | "sub" | "mul" | "div" | "mod"
one ::= "sum" | "prod"
"""  # noqa: E501
HEAD = """Each integer sequence is made by a short program. n is the position, starting at 0.
(a k) is the term k places back. (first k) is term number k. div is whole division.
(if c x y) is x when c is above 0, else y. (sum e) and (prod e) run over positions 0..n.
(loop body count start) repeats body count times; s is the running value, i the round from 1.

"""


def judge(text: str, terms: Sequence[int]) -> str:
    """``right``, ``wrong`` (fits the shown terms, not the hidden ones), ``miss`` or ``invalid``."""
    shown = tuple(terms[:SHOWN])
    try:
        program = read(text.strip())
        made = evaluate(program, SHOWN + EXTRA, terms=shown).values
    except (ProgramError, ValueError, KeyError, RecursionError):
        return "invalid"
    if made[:SHOWN] != shown:
        return "miss"
    return "right" if made[SHOWN:] == tuple(terms[SHOWN : SHOWN + EXTRA]) else "wrong"


def prompt_head() -> str:
    lines = [HEAD]
    for text, first in EXAMPLES:
        values = evaluate(read(text), SHOWN, terms=first).values
        lines.append(f"sequence: {', '.join(map(str, values))}\nprogram: {text}\n\n")
    return "".join(lines)


def trial(ids_terms: Iterable[Sequence[int]], propose: Callable[[str], Iterable[str]], seconds: float) -> dict:
    head, began = prompt_head(), time.monotonic()
    counts = {"right": 0, "wrong": 0, "miss": 0, "invalid": 0}
    solved: list[int] = []
    false_only: list[int] = []
    rows = 0
    for place, terms in enumerate(ids_terms):
        if time.monotonic() - began > seconds:
            break
        rows += 1
        outcomes = []
        for text in propose(f"{head}sequence: {', '.join(map(str, terms[:SHOWN]))}\nprogram:"):
            outcome = judge(text, terms)
            counts[outcome] += 1
            outcomes.append(outcome)
            if outcome in ("right", "wrong"):
                break  # the world sees only the shown terms: the first program that fits them is the answer
        if outcomes and outcomes[-1] == "right":
            solved.append(place)
        elif outcomes and outcomes[-1] == "wrong":
            false_only.append(place)
        print(f"row {place}: {outcomes[-1] if outcomes else 'none'}", flush=True)
    return {"rows": rows, "proposals": counts, "solved": solved, "false": false_only,
            "seconds": round(time.monotonic() - began)}


def probe(pack: Path, count: int) -> list[tuple[int, ...]]:
    every = sorted(load(pack, "practice", uses=["practice"]).values(), key=lambda entry: entry.id)
    random.Random(PROBE_SEED).shuffle(every)
    return [entry.terms for entry in every[:count]]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pack", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--rows", type=int, default=100)
    parser.add_argument("--tries", type=int, default=6)
    parser.add_argument("--seconds", type=int, default=2400)
    options = parser.parse_args()
    from llama_cpp import Llama, LlamaGrammar  # installed only in the job of the trial

    model = Llama(model_path=str(options.model), n_ctx=2048, n_threads=4, seed=PROBE_SEED, verbose=False)
    grammar = LlamaGrammar.from_string(GRAMMAR, verbose=False)

    def propose(prompt: str) -> Iterable[str]:
        for attempt in range(options.tries):
            answer = model.create_completion(prompt, grammar=grammar, max_tokens=64, seed=PROBE_SEED + attempt,
                                             temperature=0.0 if attempt == 0 else 0.8)
            yield answer["choices"][0]["text"]

    print("RESULT " + json.dumps(trial(probe(options.pack, options.rows), propose, options.seconds)), flush=True)


if __name__ == "__main__":
    main()
