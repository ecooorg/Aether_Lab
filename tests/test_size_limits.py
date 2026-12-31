import json
import subprocess

from scripts import size_limits


def test_data_folder_and_history_are_not_counted(tmp_path, monkeypatch):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "a.py").write_bytes(b"x" * 1024 * 1024)
    (tmp_path / "data").mkdir()
    (tmp_path / "data/big.bin").write_bytes(b"x" * 9 * 1024 * 1024)
    subprocess.run(["git", "-C", str(tmp_path), "add", "-A"], check=True)
    monkeypatch.setattr(size_limits, "ROOT", tmp_path)
    assert size_limits.tracked_mb() == 1.0


def test_limits_pause_and_default(tmp_path, monkeypatch):
    config = tmp_path / "limits.json"
    monkeypatch.setattr(size_limits, "CONFIG", config)
    assert size_limits.limits() == {"repo_mb": 500.0, "data_repo_mb": 1024.0}
    config.write_text(json.dumps({"repo_mb": 0.0001}))
    monkeypatch.setattr(size_limits, "tracked_mb", lambda: 1.0)
    monkeypatch.delenv("ECOOORG_DATA_TOKEN", raising=False)
    assert size_limits.status()["paused"] is True
