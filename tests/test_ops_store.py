"""ops/store.py: data stores are folders of main; put never overwrites a store changed after get (Core C2)."""

import importlib.util
import io
import json
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "ops" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


store = load("store")
pull_submissions = load("pull_submissions")


def git(*args, cwd=None):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


def remote(tmp_path, monkeypatch):
    bare = tmp_path / "remote.git"
    git("init", "-q", "--bare", "-b", "main", str(bare))
    work = tmp_path / "seed"
    git("init", "-q", "-b", "main", str(work))
    (work / store.PREFIX / "lab-ledger").mkdir(parents=True)
    (work / store.PREFIX / "lab-ledger" / "evidence.jsonl").write_text("one\n")
    (work / "code.py").write_text("x = 1\n")
    git("add", "-A", cwd=work)
    git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "seed", cwd=work)
    git("push", "-q", str(bare), "main", cwd=work)
    monkeypatch.setenv("STORE_REMOTE", f"file://{bare}")
    return bare


def test_private_store_ceiling_matches_owner_authorization():
    assert store.DATA_LIMIT_BYTES == 500 * 1024 * 1024


def test_private_store_writer_enforces_500_mib_ceiling():
    source = (ROOT / "ops" / "store.py").read_text(encoding="utf-8")
    assert store.DATA_LIMIT_BYTES == 500 * 1024 * 1024
    assert "hard limit is 500 MiB" in source


def test_get_put_round_trip_and_conflict(tmp_path, monkeypatch):
    remote(tmp_path, monkeypatch)
    monkeypatch.setattr(
        store,
        "projected_data_bytes",
        lambda name, replacement: sum(
            item.stat().st_size for item in replacement.rglob("*") if item.is_file()
        ),
    )
    first, second = tmp_path / "a", tmp_path / "b"
    store.get("lab-ledger", first)
    store.get("lab-ledger", second)
    assert (first / "evidence.jsonl").read_text() == "one\n"
    (first / "evidence.jsonl").write_text("one\ntwo\n")
    assert store.put("lab-ledger", first, "add two") == 0
    (second / "evidence.jsonl").write_text("one\nthree\n")
    assert store.put("lab-ledger", second, "add three") == store.CONFLICT  # never overwrites "two"
    store.get("lab-ledger", second)
    assert (second / "evidence.jsonl").read_text() == "one\ntwo\n"
    new = tmp_path / "c"
    store.get("checkpoints", new)  # a store that does not exist yet starts empty
    (new / "x.json").write_text("{}")
    assert store.put("checkpoints", new, "new store") == 0
    check = tmp_path / "check"
    git("clone", "-q", str(tmp_path / "remote.git"), str(check))
    assert (check / "code.py").exists() and (check / store.PREFIX / "checkpoints" / "x.json").exists()
    assert not (check / store.PREFIX / "checkpoints" / store.BASE).exists()


def test_pull_submissions_reads_artifacts(tmp_path):
    config = tmp_path / "projects.json"
    config.write_text(json.dumps({"projects": {"p": {"repository": "o/p", "intake_workflow": "s.yml"}, "q": {}}}))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("a.json", "{}")
        z.writestr("notes.txt", "x")

    def api(path):
        if path.startswith("repos/o/p/actions/workflows/s.yml/runs"):
            return json.dumps({"workflow_runs": [{"id": 5, "created_at": "2026-12-24T04:10:26Z"}]}).encode()
        if path == "repos/o/p/actions/runs/5/artifacts":
            return json.dumps(
                {"artifacts": [{"id": 9, "name": "lab-submissions"}, {"id": 8, "name": "other"}]}
            ).encode()
        if path == "repos/o/p/actions/artifacts/9/zip":
            return buf.getvalue()
        raise AssertionError(path)

    assert pull_submissions.pull(config, tmp_path / "out", 5, api) == {"p": 1}
    pulled = tmp_path / "out" / "p" / "submissions" / "a.json"
    assert pulled.stat().st_mtime == 1798085426  # the run's time, which orders the intake


def test_genesis_population_is_unpacked_once_per_artifact(tmp_path):
    spec = importlib.util.spec_from_file_location("population", ROOT / "ops" / "data-archive" / "population.py")
    population = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(population)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("archive/t.json", "{}")
        z.writestr("../evil.txt", "x")
    listing = {"artifacts": [{"id": 4, "created_at": "2026-12-19T10:00:00Z", "workflow_run": {"id": 1}}]}

    def api(path):
        return buf.getvalue() if path.endswith("/zip") else json.dumps(listing).encode()

    target = tmp_path / "data" / "evolution" / "genesis"
    assert population.refresh(target, api).startswith("updated")
    assert (target / "archive" / "t.json").exists() and not (tmp_path / "data" / "evolution" / "evil.txt").exists()
    assert population.refresh(target, api) == "unchanged"
