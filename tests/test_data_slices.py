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
