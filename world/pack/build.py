"""Builds the frozen data pack from the public export of the encyclopedia.

    python -m world.pack.build --source <clone of oeis/oeisdata> --out <folder> [--pack 2]

The same source commit gives the same files, byte for byte. Contract: WORLD_SPECIFICATION.md in
ecooorg/Aether, section 2.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import subprocess
from collections import Counter
from collections.abc import Iterator, Sequence
from pathlib import Path

from world.pack.families import arrange, family, signs

PACK_VERSION = "1"
SEED = "aether-world-1"
SEED_2 = "aether-world-2"
SEQUENCES = 60_000
MORE = 60_000
SHOWN, EXTRA, LEAST, MOST = 12, 3, 24, 40
LARGEST = 10**12
KEYWORDS = frozenset({"dead", "word", "cons", "tabl", "tabf", "dumb", "less", "fini"})
PARTS = ("practice", "tuning", "final")
PROBE = 2000
FIELD = re.compile(r"^%([STUK]) A\d{6} (.*)$", re.MULTILINE)

NOTICE = """Sequences of the united agent Aether, pack {version}

Extracted from The On-Line Encyclopedia of Integer Sequences (OEIS), https://oeis.org, through its Git export
https://github.com/oeis/oeisdata at commit {commit}. Copyright the OEIS Foundation Inc.
Licence: Creative Commons Attribution Share-Alike 4.0, https://creativecommons.org/licenses/by-sa/4.0/
This extract is available under the same licence.

Changes: {count} entries were drawn; only their numbers and at most {most} terms were kept; names, comments,
formulas and programs were removed; a family computed from the first {shown} terms was added; the entries were
divided into parts.
"""


def fraction(*text: object) -> float:
    """A number from 0 to 1 that depends on the text only."""
    return int.from_bytes(hashlib.sha256(":".join(map(str, text)).encode()).digest()[:8]) / 2**64


def parse(text: str) -> tuple[list[int], set[str]]:
    lines: dict[str, str] = {}
    for kind, rest in FIELD.findall(text):
        lines[kind] = lines.get(kind, "") + rest.strip() + ("," if kind != "K" else "")
    joined = "".join(lines.get(kind, "") for kind in "STU")
    terms = [int(x) for x in joined.split(",") if x.strip()]
    return terms, set(lines.get("K", "").replace(" ", "").split(","))


def usable(terms: Sequence[int], keywords: set[str]) -> list[int] | None:
    """At most ``MOST`` terms up to the first too large one, or None when the entry does not qualify."""
    kept = []
    for term in terms[:MOST]:
        if abs(term) >= LARGEST:
            break
        kept.append(term)
    return kept if len(kept) >= LEAST and not keywords & KEYWORDS else None


def drawn(source: Path, count: int | None = None) -> dict[str, list[int]]:
    """The entries of the pack: every number has its place in one fixed random order."""
    files = {path.stem: path for path in source.glob("seq/A*/A*.seq")}
    chosen: dict[str, list[int]] = {}
    for name in sorted(files, key=lambda a: hashlib.sha256(f"{SEED}:{a}".encode()).digest()):
        terms = usable(*parse(files[name].read_text(encoding="utf-8", errors="replace")))
        if terms is not None:
            chosen[name] = terms
            if len(chosen) == (count or SEQUENCES):
                break
    return dict(sorted(chosen.items()))


def alike(terms: Sequence[int]) -> Iterator[tuple[int, ...]]:
    """Stretches that are equal for sequences that are equal, shifted, negated or multiples of each other."""
    for start in range(4):
        for length, least in ((12, 5), (20, 2)):
            part = terms[start : start + length]
            if len(part) == length and len(set(part)) >= least:
                divisor = math.gcd(*part) or 1
                sign = -1 if next((x for x in part if x), 1) < 0 else 1
                yield (length, *(sign * x // divisor for x in part))
                break


def groups(entries: dict[str, list[int]]) -> dict[str, str]:
    """Entry to the first entry of its group."""
    parent = {name: name for name in entries}

    def root(name: str) -> str:
        while parent[name] != name:
            parent[name] = parent[parent[name]]
            name = parent[name]
        return name

    owner: dict[tuple[int, ...], str] = {}
    for name, terms in entries.items():
        for stretch in alike(terms):
            other = owner.setdefault(stretch, name)
            a, b = sorted((root(name), root(other)))
            parent[b] = a
    return {name: root(name) for name in entries}


def part_of(group: str) -> str:
    place = fraction(SEED, "part", group)
    return "practice" if place < 0.70 else "tuning" if place < 0.85 else "final"


def use_of(part: str, group: str) -> str:
    """The narrower set inside a part."""
    if part == "tuning":
        return "tuning-" + "abc"[int(3 * fraction(SEED, "tuning", group))]
    return part


def build(source: Path) -> dict[str, bytes]:
    commit = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"], text=True).strip()
    entries = drawn(source)
    if len(entries) != SEQUENCES:
        raise ValueError(f"only {len(entries)} usable entries")
    group = groups(entries)
    part = {name: part_of(group[name]) for name in entries}
    first_ones = sorted({g for name, g in group.items() if part[name] == "practice"},
                        key=lambda g: fraction(SEED, "probe", g))
    probe: set[str] = set()
    members: dict[str, list[str]] = {}
    for name in entries:
        members.setdefault(group[name], []).append(name)
    for g in first_ones:
        if len(probe) >= PROBE:
            break
        probe.update(members[g])
    table = arrange(signs(terms[:SHOWN]) for name, terms in entries.items() if part[name] == "practice")
    rows: dict[str, list[str]] = {name: [] for name in PARTS}
    use_count: Counter[str] = Counter()
    family_count: dict[str, Counter[str]] = {name: Counter() for name in PARTS}
    for name, terms in entries.items():
        where = part[name]
        use = "probe" if name in probe else use_of(where, group[name])
        kind = family(terms[:SHOWN], table)
        rows[where].append(json.dumps({"id": name, "use": use, "family": kind, "terms": terms}, separators=(",", ":")))
        use_count[use] += 1
        family_count[where][kind] += 1
    files = {f"{name}.jsonl": ("\n".join(lines) + "\n").encode() for name, lines in rows.items()}
    files["NOTICE.txt"] = NOTICE.format(
        version=PACK_VERSION, commit=commit, count=SEQUENCES, most=MOST, shown=SHOWN).encode()
    manifest = {
        "schema": "world-pack@1",
        "pack": PACK_VERSION,
        "source": {"repository": "https://github.com/oeis/oeisdata", "commit": commit},
        "seed": SEED,
        "rules": {"shown": SHOWN, "extra": EXTRA, "least": LEAST, "most": MOST, "largest": LARGEST,
                  "without_keywords": sorted(KEYWORDS)},
        "counts": {**{name: len(lines) for name, lines in rows.items()}, "groups": len(set(group.values()))},
        "uses": dict(sorted(use_count.items())),
        "families": {name: dict(sorted(count.items())) for name, count in family_count.items()},
        "family_table": table,
        "files": {name: {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
                  for name, data in sorted(files.items())},
    }
    files["manifest.json"] = (json.dumps(manifest, indent=1, sort_keys=True) + "\n").encode()
    return files


def extend(source: Path, first: dict[str, bytes], more: int = MORE) -> dict[str, bytes]:
    """Pack 2: pack 1 with more practice sequences and tuning parts that nobody has used.

    The final test stays byte for byte that of pack 1. A new sequence whose group reaches an old tuning or final
    entry is left out. A new sequence in a group with old practice entries goes to practice. A group of new
    sequences only goes to practice or to one of the three new tuning parts.
    """
    base = json.loads(first["manifest.json"])
    old = {row["id"]: (name, row) for name in PARTS
           for row in map(json.loads, first[f"{name}.jsonl"].decode().splitlines())}
    entries = drawn(source, SEQUENCES + more)
    if len(entries) != SEQUENCES + more or not old.keys() <= entries.keys():
        raise ValueError("the source does not give pack 1 and enough further entries")
    group = groups(entries)
    held: dict[str, set[str]] = {}
    for name, (part, _) in old.items():
        held.setdefault(group[name], set()).add(part)
    table = base["family_table"]
    rows = {name: first[f"{name}.jsonl"].decode().splitlines() for name in PARTS}
    rows["tuning"] = []
    added: Counter[str] = Counter()
    for name, terms in entries.items():
        if name in old:
            continue
        g = group[name]
        if g in held:
            if held[g] != {"practice"}:
                added["left_out"] += 1
                continue
            part = use = "practice"
        elif fraction(SEED_2, "part", g) < 0.80:
            part = use = "practice"
        else:
            part, use = "tuning", "tuning-" + "abc"[int(3 * fraction(SEED_2, "tuning", g))]
        rows[part].append(json.dumps(
            {"id": name, "use": use, "family": family(terms[:SHOWN], table), "terms": terms}, separators=(",", ":")))
        added[use] += 1
    files = {f"{name}.jsonl": ("\n".join(lines) + "\n").encode() for name, lines in rows.items()}
    files["NOTICE.txt"] = NOTICE.format(version="2", commit=base["source"]["commit"],
                                        count=sum(map(len, rows.values())), most=MOST, shown=SHOWN).encode()
    uses: Counter[str] = Counter()
    families: dict[str, Counter[str]] = {name: Counter() for name in PARTS}
    for part, lines in rows.items():
        for row in map(json.loads, lines):
            uses[row["use"]] += 1
            families[part][row["family"]] += 1
    manifest = dict(base, pack="2", seed=SEED_2,
                    counts={**{name: len(lines) for name, lines in rows.items()}, "groups": len(set(group.values()))},
                    uses=dict(sorted(uses.items())), added=dict(sorted(added.items())),
                    families={name: dict(sorted(count.items())) for name, count in families.items()},
                    files={name: {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
                           for name, data in sorted(files.items())})
    files["manifest.json"] = (json.dumps(manifest, indent=1, sort_keys=True) + "\n").encode()
    return files


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--pack", choices=["1", "2"], default="1")
    args = parser.parse_args()
    files = build(args.source)
    if args.pack == "2":
        files = extend(args.source, files)
    args.out.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (args.out / name).write_bytes(data)
    print(json.dumps({"files": {name: hashlib.sha256(data).hexdigest() for name, data in sorted(files.items())}}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
