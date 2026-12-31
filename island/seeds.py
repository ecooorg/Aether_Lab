"""Which island numbers have been lived on, over all the lives kept: an island used once is not new any more.

`python -m island.seeds store/*/lives.json* > table.md`
"""

import argparse
from collections import defaultdict

from . import series


def ranges(numbers: set[int]) -> str:
    """1, 2, 3, 7 -> "1-3, 7"."""
    out: list[list[int]] = []
    for n in sorted(numbers):
        if out and n == out[-1][1] + 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return ", ".join(str(a) if a == b else f"{a}-{b}" for a, b in out)


def used(lives: list[dict]) -> dict:
    """island kind -> the numbers lived on."""
    out: dict = defaultdict(set)
    for life in lives:
        if "seed" in life:
            out[life.get("island") or "first"].add(life["seed"])
    return dict(out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("lives", nargs="+")
    lives: list = []
    for path in parser.parse_args().lives:
        lives += series.read(path)
    print("| Island | Numbers lived on (from every series kept) |\n| --- | --- |")
    for kind, numbers in sorted(used(lives).items()):
        print(f"| {kind} | {ranges(numbers)} |")


if __name__ == "__main__":
    main()
