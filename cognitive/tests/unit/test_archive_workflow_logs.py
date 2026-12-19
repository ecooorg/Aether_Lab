"""Workflow log archive: every completed run attempt is copied once into the workflow-logs branch, nothing is lost."""

import gzip
import importlib.util
import io
import json
import re
import zipfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / ".github" / "scripts" / "archive_workflow_logs.py"
WORKFLOW = (ROOT / ".github" / "workflows" / "archive_workflow_logs.yml").read_text(encoding="utf-8")
_spec = importlib.util.spec_from_file_location("archive_workflow_logs", SCRIPT)
arch = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(arch)

NOW = datetime(2026, 12, 13, 12, 0, tzinfo=UTC)


def log_zip(text: str) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as bundle:
        bundle.writestr("1_build.txt", f"build {text}\n")
        bundle.writestr("build/1_Set up job.txt", "step copy that must not be duplicated\n")
        bundle.writestr("0_lint.txt", f"lint {text}\n")
    return buffer.getvalue()


def run(run_id, minutes_ago, status="completed", conclusion="success", attempt=1, path=".github/workflows/ci.yml"):
    created = arch.fmt_time(NOW - timedelta(minutes=minutes_ago))
    return {
        "id": run_id, "name": "CI", "path": path, "status": status, "conclusion": conclusion, "run_attempt": attempt,
        "created_at": created, "updated_at": created, "event": "push", "head_branch": "main", "head_sha": "abc",
        "html_url": f"https://example.invalid/{run_id}",
    }


class FakeApi:
    def __init__(self, runs, errors=None, total=None):
        self.runs = runs
        self.errors = errors or {}
        self.total = total
        self.calls = []

    def __call__(self, path):
        self.calls.append(path)
        if "/logs" in path:
            if path in self.errors:
                raise self.errors[path]
            return log_zip(path)
        query = dict(part.split("=", 1) for part in path.split("?", 1)[1].split("&"))
        start, end = (arch.parse_time(t) for t in query["created"].split(".."))
        inside = [r for r in self.runs if start <= arch.parse_time(r["created_at"]) <= end]
        total = self.total(start, end, len(inside)) if self.total else len(inside)
        page = int(query["page"])
        return json.dumps({"total_count": total, "workflow_runs": inside[(page - 1) * 100:page * 100]}).encode()

    def downloads(self):
        return [c for c in self.calls if "/logs" in c]


def one_pass(root, api, max_runs=50):
    archive = arch.Archive(root)
    stats = arch.run_pass(archive, "o/r", api, NOW, max_runs, 1, float("inf"))
    archive.save()
    return stats


def test_completed_runs_are_stored_per_workflow_with_index_and_state(tmp_path):
    api = FakeApi([run(1, 30), run(2, 20, conclusion="failure", path=".github/workflows/Lab Ledger.yml")])
    stats = one_pass(tmp_path, api)
    assert stats["archived"] == 2
    first = tmp_path / "workflow-logs/ci/2026-12-13/1-a1-success.summary.gz"  # Core C2: successful runs as summary
    text = gzip.decompress(first.read_bytes()).decode()
    assert text.startswith("run_id: 1\n") and "sha: abc" in text
    assert text.index("0_lint.txt") < text.index("1_build.txt") and "step copy" not in text
    assert (tmp_path / "workflow-logs/lab-ledger/2026-12-13/2-a1-failure.log.gz").exists()
    index = (tmp_path / "workflow-logs/_index/2026-12-13.tsv").read_text().splitlines()
    assert index[0].split("\t") == list(arch.INDEX_FIELDS) and len(index) == 3
    assert json.loads((tmp_path / "workflow-logs/_state.json").read_text())["cursor"] == arch.fmt_time(NOW)
    assert (tmp_path / "README.md").exists()


def test_a_second_pass_downloads_nothing_again(tmp_path):
    api = FakeApi([run(1, 30), run(2, 20)])
    one_pass(tmp_path, api)
    again = FakeApi(api.runs)
    assert one_pass(tmp_path, again)["archived"] == 0
    assert again.downloads() == []


def test_a_run_in_progress_holds_the_cursor_until_it_completes(tmp_path):
    runs = [run(1, 30, status="in_progress", conclusion=None), run(2, 20)]
    one_pass(tmp_path, FakeApi(runs))
    state = json.loads((tmp_path / "workflow-logs/_state.json").read_text())
    assert state["cursor"] == runs[0]["created_at"]
    runs[0].update(status="completed", conclusion="cancelled")
    api = FakeApi(runs)
    assert one_pass(tmp_path, api)["archived"] == 1
    assert (tmp_path / "workflow-logs/ci/2026-12-13/1-a1-cancelled.header.gz").exists()  # Core C2: header only


def test_expired_logs_are_recorded_once_and_not_retried(tmp_path):
    gone = arch.ApiError("HTTP 410", gone=True)
    api = FakeApi([run(1, 30)], errors={"repos/o/r/actions/runs/1/logs": gone})
    assert one_pass(tmp_path, api)["unavailable"] == 1
    assert "unavailable" in (tmp_path / "workflow-logs/_index/2026-12-13.tsv").read_text()
    retry = FakeApi(api.runs, errors=api.errors)
    one_pass(tmp_path, retry)
    assert retry.downloads() == []


def test_a_failing_download_is_retried_then_recorded_after_three_passes(tmp_path):
    error = {"repos/o/r/actions/runs/1/logs": arch.ApiError("HTTP 502")}
    for expected in (0, 0, 1):
        stats = one_pass(tmp_path, FakeApi([run(1, 30), run(2, 20)], errors=error))
        assert stats["unavailable"] == expected
    assert (tmp_path / "workflow-logs/ci/2026-12-13/2-a1-success.summary.gz").exists()
    assert json.loads((tmp_path / "workflow-logs/_state.json").read_text())["failures"] == {}


def test_the_download_budget_resumes_where_it_stopped(tmp_path):
    runs = [run(i, 40 - i) for i in range(1, 4)]
    assert one_pass(tmp_path, FakeApi(runs), max_runs=1)["archived"] == 1
    assert one_pass(tmp_path, FakeApi(runs), max_runs=1)["archived"] == 1
    assert one_pass(tmp_path, FakeApi(runs), max_runs=5)["archived"] == 1
    assert len(list((tmp_path / "workflow-logs/ci").rglob("*.summary.gz"))) == 3


def test_earlier_attempts_use_the_attempt_endpoint(tmp_path):
    api = FakeApi([run(7, 30, attempt=2)])
    one_pass(tmp_path, api)
    assert api.downloads() == ["repos/o/r/actions/runs/7/attempts/1/logs", "repos/o/r/actions/runs/7/logs"]
    assert (tmp_path / "workflow-logs/ci/2026-12-13/7-a1-earlier-attempt.log.gz").exists()  # kept in full


def test_a_crowded_window_is_split_below_the_listing_limit(tmp_path):
    def total(start, end, count):
        return 5000 if end - start > timedelta(minutes=30) else count

    api = FakeApi([run(1, 30), run(2, 10)], total=total)
    assert one_pass(tmp_path, api)["archived"] == 2


def test_workflow_writes_only_the_log_branch_with_minimal_permissions():
    assert re.search(r"(?m)^\s+- cron: ", WORKFLOW) and "workflow_dispatch:" in WORKFLOW
    assert "contents: write" in WORKFLOW and "actions: read" in WORKFLOW
    assert "HEAD:refs/heads/workflow-logs" in WORKFLOW
    assert not re.search(r"refs/heads/main|push[^\n]*\bmain\b|--force|-f origin", WORKFLOW)
    assert "group: archive-workflow-logs" in WORKFLOW and "cancel-in-progress: false" in WORKFLOW
    assert "ref: main" in WORKFLOW and "persist-credentials: false" in WORKFLOW
    for line in WORKFLOW.splitlines():
        if "uses:" in line:
            assert re.search(r"@[0-9a-f]{40}\b", line), line


@pytest.mark.parametrize("bad", ["GEMINI", "API_KEY", "secrets."])
def test_workflow_uses_no_secrets(bad):
    assert bad not in WORKFLOW
