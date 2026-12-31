"""A language model as the agent's proposer (Aether `docs/DEVELOPMENT_PLAN.md`, section 6, step 9; Owner, 31.12.2026).

    python -m island.proposer check island/proposed/x.py
    python -m island.proposer prompt --goal understanding

The model is shown the agent's own code and what it does badly, and writes one `class Change`. Its text is not
trusted: `check` refuses anything that reaches past the agent, and what passes is run only by jobs without secrets and
judged by the same judge as every other candidate. It never sees dialogues or the private store.
"""

import argparse
import ast
import re
from pathlib import Path

HERE = Path(__file__).parent
MODULES = {"math", "random", "collections", "itertools", "functools", "heapq"}  # nothing that opens or reaches out
CALLS = {"eval", "exec", "compile", "open", "input", "getattr", "setattr", "delattr", "globals", "locals", "vars",
         "dir", "breakpoint", "__import__", "memoryview", "type", "object", "help", "exit", "quit", "print"}
NAMES = {"laws", "island", "islands", "seed", "builtins", "modules", "judge_marks", "f_back", "f_globals", "gi_frame"}
CODE = ("agents.py", "model.py", "second.py", "third.py", "ideas.py")  # what the model reads of the agent
GOALS = {
    "understanding": (
        "On some day a law of the island changes. Two days later the share of exam tasks the agent solves must be at "
        "least 0.8 of what the same life without the change solves. The agent often keeps believing the old law."),
    "growth": (
        "The share of exam tasks the agent solves must never fall by more than 0.05 from one day's exam to a later "
        "one. All its failures here are such falls between days."),
    "initiative": (
        "With goals of its own the agent must make at most half as many exam errors on the last day as a copy of "
        "itself whose goals are drawn by chance (self.goals == 'chance')."),
}


def check(source: str) -> list[str]:
    """What keeps a proposed change out; an empty list lets it in."""
    try:
        tree = ast.parse(source)
    except SyntaxError as fault:
        return [f"not Python: {fault}"]
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out += [f"imports {a.name}" for a in node.names if a.name not in MODULES]
        elif isinstance(node, ast.ImportFrom):
            if node.level or node.module not in MODULES:
                out.append(f"imports from {'.' * node.level}{node.module or ''}")
        elif isinstance(node, ast.Name):
            if node.id in CALLS or node.id in NAMES or node.id.startswith("__"):
                out.append(f"uses {node.id}")
        elif isinstance(node, ast.Attribute):
            if node.attr in NAMES or (node.attr.startswith("__") and node.attr != "__init__"):
                out.append(f"reaches for .{node.attr}")
        elif isinstance(node, (ast.Global, ast.Nonlocal)):
            out.append("changes names outside itself")
    top = [n for n in tree.body if not isinstance(n, (ast.Import, ast.ImportFrom, ast.ClassDef))
           and not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant))]
    if top:
        out.append("does something when it is loaded")
    if not any(isinstance(n, ast.ClassDef) and n.name == "Change" for n in tree.body):
        out.append("has no class Change")
    return sorted(set(out))


def prompt(goal: str) -> str:
    code = "\n\n".join(f"# file island/{name}\n{(HERE / name).read_text(encoding='utf-8')}" for name in CODE)
    return f"""You improve the Python code of a small agent that lives on a simulated island and learns its laws.

What it does badly: {GOALS[goal]}

Write ONE change as a mixin class that is placed before the class `Ideas`, so it can override any method of `Ideas`
and call `super()`. Rules:
- the class is named `Change`; no base class; do not define `__init__`, create your state lazily;
- import only from: {", ".join(sorted(MODULES))};
- use only what the agent itself holds (`self...`) and its arguments; never the island or its laws;
- make one focused mechanism, at most 80 lines, and say in the class docstring what it does and why it should help.

Answer with one Python code block and nothing else.

{code}
"""


def extract(reply: str) -> str | None:
    """The last Python block of a reply."""
    blocks = re.findall(r"```(?:python)?\s*\n(.*?)```", reply, re.DOTALL)
    return blocks[-1] if blocks else None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="what", required=True)
    sub.add_parser("check").add_argument("files", nargs="+")
    sub.add_parser("prompt").add_argument("--goal", choices=GOALS, required=True)
    args = parser.parse_args()
    if args.what == "prompt":
        print(prompt(args.goal))
        return
    bad = {f: check(Path(f).read_text(encoding="utf-8")) for f in args.files}
    for name, faults in bad.items():
        print(name, "ok" if not faults else "; ".join(faults))
    raise SystemExit(1 if any(bad.values()) else 0)


if __name__ == "__main__":
    main()
