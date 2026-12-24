import hashlib
import sys
from pathlib import Path

SCRIPTS = Path(__file__).parent.parent / "ops" / "data-archive"
sys.path.insert(0, str(SCRIPTS))
import bundle  # noqa: E402
import compact  # noqa: E402


def make(root: Path, run: int, data: bytes, day: str) -> str:
    base = root / "artifacts"
    digest = hashlib.sha256(data).hexdigest()
    target = compact.object_path(base, digest)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    manifest = base / "Repo" / "flow" / str(run) / "art.json"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(compact.render({"created_at": f"{day}T00:00:00Z", "files": {"a": {"sha256": digest}}}))
    log = root / "logs" / "Repo" / "workflow-logs" / "flow" / day / f"{run}-a1-success.summary.gz"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_bytes(b"log %d" % run)
    return digest


def files(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def test_finished_days_become_one_file_each_and_keep_every_byte(tmp_path):
    root = tmp_path / "data"
    make(root, 1, b"one\n" * 900, "2026-12-01")
    shared = make(root, 2, b"same\n" * 900, "2026-12-01")
    today = make(root, 3, b"same\n" * 900, "2026-12-02")
    assert shared == today
    index = root / "logs" / "Repo" / "workflow-logs" / "_index" / "2026-12-01.tsv"
    index.parent.mkdir(parents=True)
    index.write_text("index\n")
    before = files(root)
    assert bundle.bundle(root, today="2026-12-02") == {"day_bundles_written": 1, "branch_bundles_written": 0}
    members = bundle.read_bundle(root / "days" / "2026-12-01.tar.xz")
    after = files(root)
    del after["days/2026-12-01.tar.xz"]
    assert {**members, **after} == before
    assert compact.object_path(root / "artifacts", today).is_file()  # still named by today's manifest
    assert index.is_file()


def test_late_files_join_their_day_and_a_rerun_changes_nothing(tmp_path):
    root = tmp_path / "data"
    make(root, 1, b"one", "2026-12-01")
    bundle.bundle(root, today="2026-12-02")
    make(root, 2, b"two", "2026-12-01")
    bundle.bundle(root, today="2026-12-02")
    assert len(bundle.read_bundle(root / "days" / "2026-12-01.tar.xz")) == 6
    first = files(root)
    assert bundle.bundle(root, today="2026-12-02")["day_bundles_written"] == 0
    assert files(root) == first


def test_branch_snapshot_becomes_one_reproducible_file(tmp_path):
    folder = tmp_path / "branches" / "Repo" / "topic"
    for attempt in (1, 2):
        (folder / "src").mkdir(parents=True)
        (folder / "src" / "a.py").write_text("x = 1\n")
        bundle.bundle(tmp_path, today="2026-12-02")
        packed = folder.with_name("topic.tar.xz")
        assert not folder.exists() and bundle.read_bundle(packed) == {"src/a.py": b"x = 1\n"}
        if attempt == 1:
            first = packed.read_bytes()
    assert packed.read_bytes() == first
