"""A sealed memory comes back whole or not at all, and the agent goes on from it (steps 04.2 and 04.6)."""

from pathlib import Path

import pytest

from tests.test_world_session import PLAIN, world
from world.session import restore


def memory(tmp_path: Path) -> Path:
    folder = tmp_path / "memory"
    (folder / "deep").mkdir(parents=True)
    (folder / "habits.json").write_text('{"moves": {}}\n', encoding="utf-8")
    (folder / "deep" / "solutions.jsonl").write_text('{"id": "A000001"}\n', encoding="utf-8")
    return folder


def test_what_was_sealed_comes_back(tmp_path):
    restore.seal(memory(tmp_path), tmp_path / "sealed")
    restore.restore(tmp_path / "sealed", tmp_path / "back")
    assert restore.files_of(tmp_path / "back") == restore.files_of(tmp_path / "memory")


@pytest.mark.parametrize("harm", [
    lambda s: (s / "habits.json").write_text("{}", encoding="utf-8"),
    lambda s: (s / "habits.json").unlink(),
    lambda s: (s / "more.json").write_text("{}", encoding="utf-8"),
    lambda s: (s / restore.LIST).write_text('{"schema": "world-snaps', encoding="utf-8"),
    lambda s: (s / restore.LIST).unlink(),
    lambda s: (s / "link").symlink_to(s / "habits.json"),
])
def test_a_damaged_snapshot_is_refused_and_leaves_nothing(tmp_path, harm):
    restore.seal(memory(tmp_path), tmp_path / "sealed")
    harm(tmp_path / "sealed")
    with pytest.raises(restore.Damaged):
        restore.restore(tmp_path / "sealed", tmp_path / "out" / "back")
    assert not (tmp_path / "out" / "back").exists()


def test_a_restore_cut_off_half_way_leaves_nothing(tmp_path, monkeypatch):
    restore.seal(memory(tmp_path), tmp_path / "sealed")

    def cut(source, target, **_):
        Path(target).mkdir()
        (Path(target) / "habits.json").write_text("{", encoding="utf-8")
        raise KeyboardInterrupt

    monkeypatch.setattr(restore.shutil, "copytree", cut)
    with pytest.raises(KeyboardInterrupt):
        restore.restore(tmp_path / "sealed", tmp_path / "out" / "back")
    assert list((tmp_path / "out").iterdir()) == []


def test_the_agent_goes_on_from_the_restored_memory(tmp_path):
    folders = []
    for half in ("genesis", "reverse"):
        folder = tmp_path / half
        folder.mkdir()
        (folder / "__init__.py").write_bytes((PLAIN / half / "__init__.py").read_bytes())
        (folder / "memory").mkdir()
        (folder / "memory" / "note.json").write_text("{}", encoding="utf-8")
        folders.append(folder)
    assert len(restore.rehearse(folders, world(), budget=8_000_000, goals=50, questions=60)) == 64
