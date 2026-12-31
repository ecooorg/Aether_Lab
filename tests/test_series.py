import gzip
import json

from island import series


def test_reads_plain_and_gzipped(tmp_path):
    lives = [{"seed": 1}]
    (tmp_path / "a.json").write_text(json.dumps(lives))
    (tmp_path / "b.json.gz").write_bytes(gzip.compress(json.dumps(lives).encode()))
    assert series.read(tmp_path / "a.json") == series.read(tmp_path / "b.json.gz") == lives
