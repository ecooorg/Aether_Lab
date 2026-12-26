"""The data pack: filter, groups, parts, families, and a build that repeats itself."""

from __future__ import annotations

import json
import subprocess

import pytest

from world.pack import build, families
from world.pack.families import arrange, family, signs

ENTRY = """%I {name} #1
%S {name} {a},
%T {name} {b}
%N {name} A title, 7,7,7.
%K {name} {k}
"""


def test_reading_an_entry():
    terms, keys = build.parse(ENTRY.format(name="A000001", a="1,-2,3", b="4,5", k="nonn,easy"))
    assert terms == [1, -2, 3, 4, 5] and keys == {"nonn", "easy"}


def test_filter():
    many = list(range(50))
    assert build.usable(many, {"nonn"}) == many[:40]
    assert build.usable(many[:23], set()) is None
    assert build.usable(many, {"nonn", "tabl"}) is None
    assert build.usable([*range(24), 10**12, 5], set()) == list(range(24))
    assert build.usable([*range(23), -(10**12), 5], set()) is None


def test_related_sequences_share_a_group():
    base = [n * n * n + n for n in range(30)]
    entries = {
        "A1": base,
        "A2": base[1:] + [1],
        "A3": [-2 * x for x in base],
        "A4": [n * n for n in range(30)],
        "A5": [0, 1] * 15,
        "A6": [1, 0] * 15,
        "A7": [0, 0, 1] * 10,
    }
    group = build.groups(entries)
    assert group["A1"] == group["A2"] == group["A3"] != group["A4"]
    assert group["A5"] == group["A6"] != group["A7"]


def test_signs_and_families():
    squares, parity, primes = [n * n for n in range(12)], [0, 1] * 6, [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37]
    assert signs(squares) == ("power", "plus", "rising", "distinct", "even", "thirds", "simplifies")
    assert signs(parity)[0] == "tiny" and signs(primes)[-1] == "stays"
    assert signs([2**n for n in range(12)])[0] == "fast"
    table = arrange([signs(squares)] * 300 + [signs(parity)] * 200 + [signs(primes)] * 50)
    assert family(squares, table) == "f01" and family(parity, table) == "f02"
    assert family(primes, table) in {"f01", "f02"}
    assert family([-(3**n) for n in range(12)], table) in {"f01", "f02"}  # never seen in practice


@pytest.fixture
def source(tmp_path, monkeypatch):
    monkeypatch.setattr(build, "SEQUENCES", 300)
    monkeypatch.setattr(build, "PROBE", 20)
    monkeypatch.setattr(families, "SMALLEST", 10)
    root = tmp_path / "source"
    for k in range(1, 401):
        name = f"A{k:06d}"
        terms = [(k * n * n + n * (k % 7)) % (50 + k) for n in range(30)]
        path = root / "seq" / name[:4] / f"{name}.seq"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(ENTRY.format(name=name, a=",".join(map(str, terms[:15])), b=",".join(map(str, terms[15:])),
                                     k="nonn,dead" if k % 10 == 0 else "nonn"))
    git = ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.com"]
    subprocess.run([*git[:3], "init", "-q"], check=True)
    subprocess.run([*git, "add", "."], check=True)
    subprocess.run([*git, "commit", "-qm", "source"], check=True)
    return root


def test_a_build_repeats_and_keeps_groups_together(source):
    files = build.build(source)
    assert files == build.build(source)
    manifest = json.loads(files["manifest.json"])
    assert sum(manifest["counts"][name] for name in build.PARTS) == 300
    entries, part = {}, {}
    for name in build.PARTS:
        for line in files[f"{name}.jsonl"].decode().splitlines():
            row = json.loads(line)
            entries[row["id"]], part[row["id"]] = row["terms"], name
            assert set(row) == {"id", "use", "family", "terms"}
            assert row["use"].startswith(name) or (name == "practice" and row["use"] == "probe")
    assert not any(int(name[1:]) % 10 == 0 for name in entries)
    for name, group in build.groups(entries).items():
        assert part[name] == part[group]
    assert b"creativecommons.org/licenses/by-sa/4.0" in files["NOTICE.txt"]
    assert manifest["source"]["commit"].encode() in files["NOTICE.txt"]


def test_the_second_pack_adds_practice_and_new_tuning_and_leaves_the_final_test(source, monkeypatch):
    monkeypatch.setattr(build, "SEQUENCES", 200)
    first = build.build(source)
    second = build.extend(source, first, more=150)
    assert second == build.extend(source, first, more=150)

    def rows(files, part):
        return {row["id"]: row for row in map(json.loads, files[f"{part}.jsonl"].decode().splitlines())}

    assert second["final.jsonl"] == first["final.jsonl"]
    assert rows(first, "practice").items() <= rows(second, "practice").items()
    everything = {name: row["terms"] for part in build.PARTS for name, row in rows(second, part).items()}
    old = {name for part in build.PARTS for name in rows(first, part)}
    assert len(everything) > len(old)
    assert not set(rows(second, "tuning")) & old  # tuning of pack 2 is new to everybody
    group = build.groups({**everything, **{n: r["terms"] for n, r in rows(first, "tuning").items()}})
    closed = {group[n] for part in ("tuning", "final") for n in rows(first, part)}
    closed |= {group[n] for n in rows(second, "tuning")}
    for name in set(rows(second, "practice")) - old:
        assert group[name] not in closed
    manifest = json.loads(second["manifest.json"])
    assert manifest["pack"] == "2"
    assert manifest["counts"]["practice"] == len(rows(second, "practice"))
