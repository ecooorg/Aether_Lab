"""A whole session with plain halves: it repeats itself, keeps the rules, and a forged result is discarded."""

from __future__ import annotations

import json
import random
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from world.checker import Refused
from world.compare.exam import exam, spread
from world.language import engine, read
from world.pack.load import Entry
from world.session import archive, prepare, verify
from world.session import board as boards
from world.session.halves import Doubt, Goal, load
from world.session.run import session
from world.session.tools import Meter, Tools

ROOT = Path(__file__).resolve().parents[1]
PLAIN = ROOT / "world" / "baseline"
SHA = "a" * 40
WORLD_VERSIONS = {"pack": "1", "language": "1", "board": "1"}
SHAPES = ["(mul n {})", "(sum (mul n {}))", "(add {} (mod n {}))", "(if n (add (a 1) {}) (first 0))", "(prod {})",
          "(sub (mul n n) {})"]


def world(count: int = 300, use: str = "practice") -> list[Entry]:
    rng = random.Random(5)
    entries = []
    for k in range(1, count + 1):
        text = rng.choice(SHAPES).replace("{}", rng.choice(["2", "(add 1 2)", "(add n 1)"]))
        terms = [v for v in engine.evaluate(read(text), 30, [rng.randint(1, 5)]).values if isinstance(v, int)]
        if len(terms) < 24:
            terms = list(range(k, k + 24))
        if k % 3 == 0:
            terms[rng.randrange(12, 24)] += 1
        entries.append(Entry(f"A{k:06d}", use, f"f{k % 4 + 1:02d}", tuple(terms)))
    return entries


def halves(asks: bool = False, seed: int = 1):
    genesis, reverse = load("genesis", PLAIN / "genesis", None, seed), load("reverse", PLAIN / "reverse", None, seed)
    genesis.asks = asks
    return genesis, reverse


def play(entries, asks=True, seed=1, **more):
    settings = {"number": 1, "budget": 8_000_000, "goals": 50, "questions": 60, **more}
    return session(*halves(asks, seed), entries, **settings)


def test_two_sessions_with_the_same_seed_are_equal():
    entries = world()
    one, two, other = play(entries), play(entries), play(entries, seed=2)
    assert boards.text(one.board.messages) == boards.text(two.board.messages)
    assert (one.totals, one.meter.used, one.forecast_error) == (two.totals, two.meter.used, two.forecast_error)
    assert boards.digest(one.board.messages) != boards.digest(other.board.messages)
    assert one.totals["goals"] == 50 and one.totals["matches"] > 20 and one.totals["refuted"] > 0
    assert one.meter.total <= 8_000_000 * 1.02


def test_an_exam_tells_nothing_and_counts_everything():
    entries = world(use="tuning-a")
    done = play(entries, exam=True)
    assert done.totals["goals"] == 300 and done.totals["matches"] > 50
    assert not list(done.board.of("result")) and all(r.verdict is None for r in done.results)
    with pytest.raises(Refused):
        play(entries)


def test_questions_have_a_limit():
    late = [Entry(f"A9{k:05d}", "practice", "f01", (0,) * (12 + k) + (1,) * 20) for k in range(9)]  # many rules fit
    entries = world(60) + late
    assert play(entries, goals=300, questions=500).totals["questions"] > 3
    assert play(entries, goals=300, questions=3).totals["questions"] == 3
    assert play(entries, goals=300, asks=False).totals["questions"] == 0


def test_halves_that_break_the_rules_stop_the_session():
    entries = world(60)
    genesis, reverse = halves()
    reverse.explore = lambda views, count, tools: [Goal(views[0].id, 0.5)] * 2
    with pytest.raises(ValueError):
        session(genesis, reverse, entries, number=1, budget=10**6, goals=5, questions=0)
    genesis, reverse = halves()
    reverse.criticise = lambda answers, views, tools: [Doubt(answers[0].id, 7.0)]
    with pytest.raises(ValueError):
        session(genesis, reverse, entries, number=1, budget=10**6, goals=5, questions=0)
    with pytest.raises(ValueError):
        load("genesis", PLAIN / "genesis", None, 1, ["explorer"])


def test_a_chain_cannot_spend_more_than_its_share():
    meter = Meter(1000)
    tools = Tools(meter, "solver", 300)
    tools.evaluate(read("(add n n)"), 200)
    tools.recurrences([[1, 2, 3, 4, 5, 6]] * 50)
    assert tools.spent == meter.used["solver"] <= 300
    assert Tools(meter, "critic", 5000).limit == meter.left


@pytest.fixture
def run_once(tmp_path, monkeypatch):
    """A bundle, the result of a separate process, and the entries behind them."""
    entries = world()
    task = {"session": 1, "seed": 1, "budget": 8_000_000, "goals": 50, "questions": 0, "pack": "1", "note": "test",
            "commits": {"genesis": SHA, "reverse": SHA, "lab": SHA}}
    prepare.bundle(tmp_path / "bundle", task, entries, b"licence")
    for name in ("result", "again"):
        subprocess.run(
            [sys.executable, "-m", "world.session.run", "--input", tmp_path / "bundle", "--genesis", PLAIN / "genesis",
             "--reverse", PLAIN / "reverse", "--out", tmp_path / name], check=True, cwd=ROOT, capture_output=True)
    return tmp_path, {entry.id: entry for entry in entries}


def files(folder: Path) -> dict[str, bytes]:
    return {path.relative_to(folder).as_posix(): path.read_bytes() for path in folder.rglob("*") if path.is_file()}


def test_run_and_verify(run_once):
    where, entries = run_once
    assert files(where / "result") == files(where / "again") and len(files(where / "result")) == 5
    totals = verify.verify(entries, where / "bundle", where / "result", where / "out")
    seal = json.loads((where / "out" / "seal.json").read_text())
    assert totals["matches"] > 20 and set(seal["files"]) == {
        "board.jsonl.gz", *(f"{half}/{name}" for half in verify.HALVES for name in ("row.json", "memory/state.json"))}


def forge(where: Path, change) -> Path:
    target = where / "forged"
    shutil.copytree(where / "result", target)
    messages = boards.fetch(target / "board.jsonl.gz")
    change(messages, target)
    boards.store(target / "board.jsonl.gz", messages)
    for half in verify.HALVES:
        path = target / half / "row.json"
        row = json.loads(path.read_text())
        path.write_text(json.dumps({**row, "board_sha256": boards.digest(messages)}))
    return target


def first(messages, kind, **body):
    return next(m for m in messages if m["kind"] == kind and all(m["body"][k] == v for k, v in body.items()))


def claim_a_match(messages, target):
    first(messages, "result", verdict="refuted")["body"].update(verdict="match", first_wrong=None)


def drop_a_result(messages, target):
    messages.remove(messages[-1])


def change_a_program(messages, target):
    wrong = first(messages, "result", verdict="match")["to"]
    next(m for m in messages if m["id"] == wrong)["body"]["program"] = "0"


def add_a_file(messages, target):
    (target / "genesis" / "memory" / "tool.py").write_text("print()")


def remember_a_lie(messages, target):
    row = {"id": "A000001", "program": "(prod 2)"}
    (target / "genesis" / "memory" / "solutions.jsonl").write_text(json.dumps(row) + "\n")


def change_totals(messages, target):
    path = target / "reverse" / "row.json"
    row = json.loads(path.read_text())
    row["totals"]["matches"] += 1
    path.write_text(json.dumps(row))


def speak_after_the_end(messages, target):
    messages.append({**messages[-1], "id": f"m-{len(messages) + 1:07d}"})


@pytest.mark.parametrize("change", [claim_a_match, drop_a_result, change_a_program, add_a_file, remember_a_lie,
                                    change_totals, speak_after_the_end], ids=lambda f: f.__name__)
def test_a_forged_result_is_discarded(run_once, change):
    where, entries = run_once
    with pytest.raises(ValueError):
        verify.verify(entries, where / "bundle", forge(where, change), where / "out")
    assert not (where / "out").exists()


def test_the_next_session_needs_equal_records(tmp_path):
    for half, sessions in (("genesis", [1, 2]), ("reverse", [1])):
        journal = tmp_path / half / "journal"
        journal.mkdir(parents=True)
        (journal / "sessions.jsonl").write_text("".join(json.dumps({"session": k}) + "\n" for k in sessions))
    with pytest.raises(SystemExit):
        prepare.next_session(tmp_path / "genesis", tmp_path / "reverse")
    (tmp_path / "genesis" / "journal" / "sessions.jsonl").write_text('{"session": 1}\n')
    assert prepare.next_session(tmp_path / "genesis", tmp_path / "reverse") == 2
    assert prepare.next_session(tmp_path / "none", tmp_path / "none") == 1


def test_boards_are_archived_once_and_read_back(run_once):
    where, entries = run_once
    verify.verify(entries, where / "bundle", where / "result", where / "out")
    store, journal = where / "store", where / "sessions.jsonl"
    journal.write_text((where / "out" / "genesis" / "row.json").read_text())
    with pytest.raises(SystemExit):
        archive.check(store, journal, 50)
    assert archive.add(where / "out", store) == "archived"
    assert archive.add(where / "out", store) == "already archived"
    assert archive.check(store, journal, 50) == 1
    messages = boards.fetch(archive.place(store, 1))
    boards.store(archive.place(store, 1), messages[:-1])
    for action in (lambda: archive.check(store, journal, 50), lambda: archive.add(where / "out", store)):
        with pytest.raises(SystemExit):
            action()


def test_an_exam_counts_like_the_checker():
    entries = world(use="tuning-a")
    outcome = exam(*halves(), entries, budget=8_000_000, questions=10)
    assert outcome["matches"] == sum(outcome["matched"].values()) > 50
    assert 0 < outcome["false_share"] < 1 and outcome["reference_error"] > 0
    assert spread(outcome["matched"]) > 0


def half_written(path: Path) -> None:
    path.write_bytes(path.read_bytes()[: path.stat().st_size // 2])


@pytest.mark.parametrize("cut", [
    lambda r: half_written(r / "board.jsonl.gz"),
    lambda r: (r / "board.jsonl.gz").unlink(),
    lambda r: half_written(r / "genesis" / "row.json"),
    lambda r: (r / "reverse" / "row.json").unlink(),
    lambda r: half_written(r / "reverse" / "memory" / "state.json"),
], ids=["board half written", "no board", "row half written", "no row of the other half", "memory half written"])
def test_an_interrupted_session_is_never_sealed(run_once, cut):
    where, entries = run_once
    cut(where / "result")
    with pytest.raises((ValueError, OSError, EOFError)):
        verify.verify(entries, where / "bundle", where / "result", where / "out")
    assert not (where / "out").exists()
