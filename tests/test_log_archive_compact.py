"""Workflow log archive (Core C2, owner 2026-12-19): failures in full, successes as summary, cancelled as a header."""

import gzip
import importlib.util
import io
import json
import zipfile
from datetime import UTC, datetime
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "archive_logs", Path(__file__).parents[1] / ".github" / "scripts" / "archive_workflow_logs.py"
)
arch = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(arch)

NOW = datetime(2026, 12, 19, 12, 0, tzinfo=UTC)
JOB = "\n".join(
    [
        "2026-12-19T10:00:00.1234567Z ##[group]Run setup",
        "2026-12-19T10:00:01.0000000Z Collecting packages ... noise",
        "2026-12-19T10:01:40.0000000Z 123 passed, 2 skipped in 98.00s",
        "2026-12-19T10:01:41.0000000Z ##[warning]Node 20 is deprecated",
    ]
)


def run(run_id, conclusion, created="2026-12-19T10:00:00Z", workflow_id=7):
    return {
        "id": run_id,
        "run_attempt": 1,
        "status": "completed",
        "conclusion": conclusion,
        "created_at": created,
        "updated_at": created,
        "path": ".github/workflows/ci.yml",
        "name": "CI",
        "workflow_id": workflow_id,
        "head_branch": "main",
        "head_sha": "abc",
        "event": "push",
        "html_url": "u",
    }


def zipped(text):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("0_build.txt", text)
    return buf.getvalue()


def test_compact_policy(tmp_path):
    runs = [
        run(1, "success"),
        run(2, "failure", "2026-12-19T10:01:00Z"),
        run(3, "cancelled", "2026-12-19T10:02:00Z"),
        run(4, "success", "2026-12-19T10:03:00Z"),
    ]
    calls = []

    def api(path):
        calls.append(path)
        if "/actions/runs?" in path:
            return json.dumps({"total_count": len(runs), "workflow_runs": runs}).encode()
        return zipped(JOB)

    archive = arch.Archive(tmp_path)
    archive.state["cursor"] = "2026-12-19T09:00:00Z"
    stats = arch.run_pass(archive, "o/r", api, NOW, 100, 1, float("inf"))
    archive.save()
    assert stats["archived"] == 4
    assert not any("/runs/3/" in c for c in calls)  # the cancelled run's log is never downloaded
    day = tmp_path / "workflow-logs" / "ci" / "2026-12-19"
    full = gzip.decompress((day / "2-a1-failure.log.gz").read_bytes()).decode()
    assert "Collecting packages" in full and "2026-12-19T10:00:01" not in full
    summary = gzip.decompress((day / "1-a1-success.summary.gz").read_bytes()).decode()
    assert "123 passed" in summary and "Node 20 is deprecated" in summary and "Collecting packages" not in summary
    assert "duration: 101 s" in summary
    header = gzip.decompress((day / "3-a1-cancelled.header.gz").read_bytes()).decode()
    assert "replaced_by: 4" in header
