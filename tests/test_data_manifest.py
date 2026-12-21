import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "manifest", Path(__file__).parent.parent / "ops" / "data-archive" / "manifest.py"
)
manifest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(manifest)


def make(tmp_path):
    (tmp_path / "branches" / "r" / "b").mkdir(parents=True)
    (tmp_path / "branches" / "r" / "b" / "a.jsonl").write_text('{"a":1}\n\n{"a":2}\n')
    (tmp_path / "artifacts").mkdir()
    (tmp_path / "artifacts" / "index.json").write_text("{}")
    return tmp_path


def test_counts_rows_and_groups(tmp_path):
    root = make(tmp_path)
    result = manifest.write(root, root / "MANIFEST.json")
    assert result["total"]["files"] == 2 and result["total"]["jsonl_rows"] == 2
    assert result["groups"]["branches/r"]["files"] == 1
    assert manifest.check(root, root / "MANIFEST.json") == []


def test_detects_missing_extra_and_changed_files(tmp_path):
    root = make(tmp_path)
    out = root / "MANIFEST.json"
    manifest.write(root, out)
    (root / "branches" / "r" / "b" / "a.jsonl").write_text('{"a":1}\n')
    assert manifest.check(root, out)
    manifest.write(root, out)
    (root / "branches" / "r" / "new.txt").write_text("x")
    assert manifest.check(root, out)
    manifest.write(root, out)
    (root / "artifacts" / "index.json").unlink()
    assert manifest.check(root, out)


def test_manifest_file_and_git_are_not_counted(tmp_path):
    root = make(tmp_path)
    (root / ".git").mkdir()
    (root / ".git" / "x").write_text("y")
    result = manifest.write(root, root / "MANIFEST.json")
    assert result["total"]["files"] == 2
