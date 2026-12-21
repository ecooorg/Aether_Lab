import importlib.util
import sys
from datetime import date
from pathlib import Path

SCRIPTS = Path(__file__).parent.parent / "ops" / "data-archive"
sys.path.insert(0, str(SCRIPTS))
import slices  # noqa: E402
from slices import keep_days, prune_slices, read_slice, slice_dir, write_slice  # noqa: E402

spec = importlib.util.spec_from_file_location("prune", SCRIPTS / "prune.py")
prune = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prune)

TODAY = date(2026, 12, 19)


def test_family_strips_run_id():
    assert slices.artifact_family("aether-test-evolution-123456") == "aether-test-evolution"
    assert slices.artifact_family("Capabilities") == "Capabilities"


def test_keep_days_tiers():
    days = [
        "2026-12-18",
        "2026-12-17",
        "2026-12-16",
        "2026-12-14",
        "2026-12-13",
        "2026-12-12",
        "2026-10-01",
        "2026-10-20",
    ]
    kept = keep_days(days, TODAY)
    assert {"2026-12-18", "2026-12-17", "2026-12-16"} <= kept  # daily tier
    assert "2026-12-13" in kept and "2026-12-12" not in kept  # one per week (the newest of 12-12/12-13 in that week)
    assert "2026-10-20" in kept and "2026-10-01" not in kept  # one per month
    assert keep_days([], TODAY) == set()


def test_slice_roundtrip_and_prune_budget(tmp_path):
    directory = slice_dir(tmp_path, "R", "fam", "memory/memory.db")
    for day in ("2026-12-18", "2026-12-17", "2026-12-16"):
        write_slice(directory, day, day.encode() * 50000)
    assert read_slice(directory / "2026-12-18.xz") == b"2026-12-18" * 50000
    result = prune_slices(tmp_path, TODAY, budget_bytes=1)
    assert (directory / "2026-12-18.xz").exists()  # the newest slice is never removed
    assert not (directory / "2026-12-16.xz").exists()
    assert result["slices_removed"] == 2


def test_prune_logs_keeps_index_and_recent(tmp_path):
    day_dir = tmp_path / "data" / "logs" / "R" / "workflow-logs" / "wf"
    old, new = day_dir / "2026-11-01", day_dir / "2026-12-18"
    for folder in (old, new):
        folder.mkdir(parents=True)
        (folder / "5-a1-failure.log.gz").write_bytes(b"x")
    index = tmp_path / "data" / "logs" / "R" / "workflow-logs" / "_index"
    index.mkdir(parents=True)
    (index / "2026-11-01.tsv").write_text("line\n")
    (day_dir / "2026-12-10").mkdir()
    (day_dir / "2026-12-10" / "6-a1-success.log.gz").write_bytes(b"x")
    result = prune.prune_logs(tmp_path, TODAY, 7)
    assert result["log_files_removed"] == 2
    assert (new / "5-a1-failure.log.gz").exists() and not old.exists()
    assert (index / "2026-11-01.tsv").exists()


def test_copies_and_cumulative_state_are_not_stored():
    assert slices.dropped("ace-experiment", "world_model.json", 13_000_000)  # 2.2 GB of copies on 2026-12-19
    assert slices.dropped("ace-experiment", "skills/g1.json", 1_000)
    assert slices.dropped("ace-experiment", "report.json", 10_000) is None
    assert slices.dropped("stage-a-development-matrix", "mixed/seed-0/evidence.sqlite3", 28_000)
    assert slices.dropped("stage-a-development-matrix", "matrix-summary.json", 55_000) is None
    assert slices.dropped("genesis-population", "archive/t.json", 100)
    assert slices.dropped("shadow-inputs", "big.bin", 2_000_000)  # over the object cap
    assert slices.dropped("shadow-inputs", "inputs.json", 40_000) is None


def test_collapse_folds_many_unstored_files():
    files = {f"seed-{i}/e.sqlite3": {"size": 10, "stored": False, "note": "x"} for i in range(30)}
    files["summary.json"] = {"size": 5, "stored": True, "sha256": "a"}
    out = slices.collapse(files)
    assert set(out) == {"summary.json", "_not_stored/30-files"}
    assert out["_not_stored/30-files"]["files"] == 30 and out["_not_stored/30-files"]["bytes"] == 300


def test_prune_objects_removes_only_unreferenced_verified_blobs(tmp_path):
    import hashlib
    import json

    base = tmp_path / "data" / "artifacts"
    objects = base / "objects"

    def put(data):
        sha = hashlib.sha256(data).hexdigest()
        path = objects / sha[:2] / sha
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return sha

    retained = put(b"referenced stored")
    unstored = put(b"referenced but marked unstored")
    orphan = put(b"proven orphan")
    manifest_dir = base / "Aether_Genesis" / "wf" / "1"
    manifest_dir.mkdir(parents=True)
    manifest = manifest_dir / "artifact.json"
    meta = {
        "files": {
            "stored.bin": {"sha256": retained, "stored": True},
            "historical.bin": {"sha256": unstored, "stored": False},
        }
    }
    manifest.write_text(json.dumps(meta))

    result = prune.prune_objects(tmp_path)
    assert result["manifests_scanned"] == 1
    assert result["objects_removed"] == 1
    assert result["objects_referenced"] == 2
    assert (objects / retained[:2] / retained).exists()
    assert (objects / unstored[:2] / unstored).exists()
    assert not (objects / orphan[:2] / orphan).exists()
    assert json.loads(manifest.read_text()) == meta


def test_prune_objects_fails_closed_on_malformed_manifest(tmp_path):
    import hashlib

    base = tmp_path / "data" / "artifacts"
    sha = hashlib.sha256(b"orphan").hexdigest()
    obj = base / "objects" / sha[:2] / sha
    obj.parent.mkdir(parents=True)
    obj.write_bytes(b"orphan")
    manifest = base / "Aether_Genesis" / "wf" / "1" / "bad.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text("{invalid")

    import pytest
    with pytest.raises(ValueError):
        prune.prune_objects(tmp_path)
    assert obj.exists()


def test_compact_log_names_are_pruned():
    for name in ("12-a1-success.summary.gz", "12-a1-cancelled.header.gz", "12-a1-failure.log.gz"):
        assert prune.LOG_NAME.match(name)
