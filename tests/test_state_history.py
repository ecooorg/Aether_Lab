"""Change journal of the ACE state: weekly snapshots plus one diff per experiment (owner 2026-12-19)."""

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "ops" / "data-archive"))
import state_history as sh  # noqa: E402


def _state(folder, world, skills):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "world_model.json").write_text(json.dumps(world))
    (folder / "skills").mkdir(exist_ok=True)
    for path in (folder / "skills").glob("*.json"):
        path.unlink()
    for name, body in skills.items():
        (folder / "skills" / name).write_text(json.dumps(body))


def test_diff_apply_round_trip():
    a = {"world_model.json": {"x": [1, 2, 3], "y": {"a": 1, "b": {}}, "z": "keep"}}
    b = {"world_model.json": {"x": [1, 5], "y": {"a": 2, "c": [None, True]}, "z": "keep", "n": []}}
    patch = sh.diff(a, b)
    assert sh.apply(json.loads(json.dumps(a)), patch) == b
    assert sh.apply(json.loads(json.dumps(b)), sh.diff(b, a)) == a
    assert all(path[-1] != "z" for path, _ in patch["set"])  # unchanged leaves are not in the diff


def test_journal_rebuilds_every_step(tmp_path):
    states = [
        ({"beliefs": {"p": 0.1}, "n": 1}, {"g1.json": {"uses": 1}}),
        ({"beliefs": {"p": 0.2, "q": 0.5}, "n": 2}, {"g1.json": {"uses": 2}, "g2.json": {"uses": 0}}),
        ({"beliefs": {"q": 0.6}, "n": 3}, {"g2.json": {"uses": 1}}),
        ({"beliefs": {"q": 0.7}, "n": 4}, {"g2.json": {"uses": 2}}),
    ]
    history = tmp_path / "history"
    times = [
        datetime(2026, 12, 18, tzinfo=UTC),
        datetime(2026, 12, 19, tzinfo=UTC),
        datetime(2026, 12, 21, tzinfo=UTC),
        datetime(2026, 12, 22, tzinfo=UTC),
    ]  # 21st starts a new ISO week
    _state(tmp_path / "s", *states[0])
    first = sh.load_tree(tmp_path / "s")
    for seq, ((world, skills), now) in enumerate(zip(states[1:], times[1:], strict=True), start=11):
        before = tmp_path / f"before-{seq}"
        _state(before, *(states[seq - 11]))
        _state(tmp_path / "s", world, skills)
        sh.record(before, tmp_path / "s", history, seq, f"r{seq}", now)
    assert sorted(p.name for p in (history / "snapshots").glob("*")) == ["000010.json.xz", "000012.json.xz"]
    assert sh.rebuild(history, 10) == first
    for seq in (11, 12, 13):
        world, skills = states[seq - 10]
        expected = {"world_model.json": world, **{f"skills/{k}": v for k, v in skills.items()}}
        assert sh.rebuild(history, seq) == expected
    assert len((history / "INDEX.tsv").read_text().splitlines()) == 3
