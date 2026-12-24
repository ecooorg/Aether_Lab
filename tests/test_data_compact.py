import hashlib
import sys
from pathlib import Path

SCRIPTS = Path(__file__).parent.parent / "ops" / "data-archive"
sys.path.insert(0, str(SCRIPTS))
import compact  # noqa: E402
import prune  # noqa: E402


def body(run: int) -> bytes:
    lines = [f'  "value_{i}": "{"x" * 40}",' for i in range(100)]
    return ('{\n  "boot": "' + str(run) + '",\n' + "\n".join(lines) + "\n}\n").encode() + b"\xff\r\nend"


def make(root: Path, run: int, data: bytes, day: str = "2026-12-01") -> str:
    base = root / "artifacts"
    digest = hashlib.sha256(data).hexdigest()
    path = compact.object_path(base, digest)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    manifest = base / "Repo" / "flow" / str(run) / "art.json"
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(
        compact.render({"created_at": f"{day}T00:00:00Z", "files": {"inputs.json": {"sha256": digest, "stored": True}}})
    )
    return digest


def snapshot(folder: Path) -> dict:
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def test_pack_restores_every_byte_and_leaves_today_loose(tmp_path):
    root = tmp_path / "data"
    for run in range(1, 5):
        make(root, run, body(run))
    make(root, 9, body(9), day="2026-12-02")
    before = snapshot(root / "artifacts")
    result = compact.pack(root, today="2026-12-02")
    assert result["objects_packed"] == 3 and result["manifests_packed"] == 4
    assert (root / "artifacts" / "Repo" / "flow" / "9" / "art.json").is_file()
    compact.restore(root, tmp_path / "out")
    assert snapshot(tmp_path / "out") == before
    packed = snapshot(root / "artifacts")
    assert compact.pack(root, today="2026-12-02")["objects_packed"] == 0
    assert snapshot(root / "artifacts") == packed


def test_late_manifest_joins_its_day_and_later_pass_reuses_the_base(tmp_path):
    root = tmp_path / "data"
    make(root, 1, body(1))
    make(root, 2, body(2))
    compact.pack(root, today="2026-12-02")
    make(root, 3, body(3))
    result = compact.pack(root, today="2026-12-02")
    assert result["objects_packed"] == 1
    assert len(list((root / "artifacts" / "objects").rglob("*.delta"))) == 2
    assert len(dict(compact.manifests(root / "artifacts"))) == 3


def test_prune_keeps_packed_references_and_delta_bases(tmp_path):
    root = tmp_path / "data"
    digests = [make(root, run, body(run)) for run in (1, 2)]
    compact.pack(root, today="2026-12-02")
    prune.prune_objects(root)
    for digest in digests:
        assert compact.object_bytes(root / "artifacts", digest)
    # drop the base's own manifest: the base must survive while the delta still needs it
    day = root / "artifacts" / compact.DAYS / "Repo" / "flow" / "2026-12-01.jsonl"
    rows = day.read_text().splitlines()
    day.write_text(rows[1] + "\n")
    prune.prune_objects(root)
    assert compact.object_bytes(root / "artifacts", digests[1])
    day.write_text("")
    prune.prune_objects(root)
    assert not [p for p in (root / "artifacts" / "objects").rglob("*") if p.is_file()]
