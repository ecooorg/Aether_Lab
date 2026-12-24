"""The hourly health check: rules are tested with fabricated run lists (no GitHub access)."""

import importlib.util
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("health_check_under_test", ROOT / "scripts/health_check.py")
hc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hc)

NOW = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)


def run(name, minutes_ago, conclusion="success", number=1):
    created = (NOW - timedelta(minutes=minutes_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {"id": number, "name": name, "conclusion": conclusion, "created_at": created, "event": "push"}


def test_a_workflow_is_red_only_when_its_newest_real_run_failed():
    runs = [run("CI", 30, "failure", 1), run("CI", 10, "success", 2), run("Loop", 5, "failure", 3), run("Loop", 2, "cancelled", 4)]
    result = {item["name"]: item["ok"] for item in hc.evaluate_red(runs, set())}
    assert result == {"red: CI": True, "red: Loop": False}  # a cancelled run is not a recovery
    assert hc.evaluate_red(runs, {"Loop"})[-1]["name"] == "red: CI"


def test_liveness_needs_a_recent_success_not_just_a_recent_run():
    rules = [{"workflow": "Worker", "max_age_min": 60}]
    assert hc.evaluate_liveness([run("Worker", 20)], rules, NOW)[0]["ok"]
    assert not hc.evaluate_liveness([run("Worker", 90)], rules, NOW)[0]["ok"]
    assert not hc.evaluate_liveness([run("Worker", 5, "failure")], rules, NOW)[0]["ok"]
    assert not hc.evaluate_liveness([], rules, NOW)[0]["ok"]


def test_branch_age_and_unreadable_branch():
    rule = {"branch": "ledger", "max_age_min": 60}
    assert hc.evaluate_branch(rule, "2026-12-13T11:30:00Z", NOW)["ok"]
    assert not hc.evaluate_branch(rule, "2026-12-13T09:00:00Z", NOW)["ok"]
    assert not hc.evaluate_branch(rule, None, NOW)["ok"]


def test_unrecorded_runs_are_found_after_the_grace_period_only():
    rule = {"workflow": "Worker", "min_age_min": 30}
    runs = [run("Worker", 120, number=1), run("Worker", 100, number=2), run("Worker", 90, "cancelled", 3), run("Worker", 10, number=4), run("Other", 200, number=5)]
    assert hc.evaluate_unrecorded(rule, runs, {"1", "2"}, set(), NOW)["ok"]  # 4 is too new, 3 was cancelled, 5 is another workflow
    lost = hc.evaluate_unrecorded(rule, runs, {"1"}, set(), NOW)
    assert not lost["ok"] and "2" in lost["detail"]
    assert hc.evaluate_unrecorded(rule, runs, {"1"}, {"2"}, NOW)["ok"]  # skipped.txt: deliberately not recorded


def test_extra_results_and_peers():
    assert [item["ok"] for item in hc.evaluate_extra([{"name": "a", "ok": True}, {"name": "b", "ok": False, "detail": "bad"}])] == [True, False]
    assert hc.evaluate_peer("o/r", [run("Health Check", 30)], 240, NOW)["ok"]
    assert not hc.evaluate_peer("o/r", [run("Health Check", 400)], 240, NOW)["ok"]
    assert hc.evaluate_peer("o/r", [], 240, NOW)["ok"]  # not deployed yet
    assert not hc.evaluate_peer("o/r", None, 240, NOW)["ok"]


def test_the_issue_is_opened_once_updated_on_change_repeated_rarely_and_closed():
    problems = [hc.check("red: CI", False, "x")]
    assert hc.decide_issue(None, problems, NOW) == "open"
    assert hc.decide_issue(None, [], NOW) == "none"
    body = hc.issue_text("o/r", "owner", problems, "table", hc.fingerprint(problems), NOW)
    assert body.startswith("@owner") and "fp=" in body
    existing = {"number": 7, "body": body}
    assert hc.decide_issue(existing, problems, NOW + timedelta(hours=1)) == "quiet"  # the same problem is not repeated every hour
    assert hc.decide_issue(existing, problems, NOW + timedelta(hours=hc.REMIND_HOURS + 1)) == "remind"
    assert hc.decide_issue(existing, problems + [hc.check("alive: W", False, "y")], NOW) == "update"
    assert hc.decide_issue(existing, [], NOW) == "close"


def test_the_fingerprint_ignores_the_changing_numbers_in_the_details():
    assert hc.fingerprint([hc.check("alive: W", False, "10 min")]) == hc.fingerprint([hc.check("alive: W", False, "99 min")])


def test_the_configuration_is_valid_and_the_workflow_is_safe():
    config = json.loads((ROOT / ".github/health-check.json").read_text())
    assert config["repo"].startswith("ecooorg/") and config["liveness"] and config["peers"]
    text = (ROOT / ".github/workflows/health-check.yml").read_text()
    assert "issues: write" in text and "contents: write" not in text and "secrets." not in text
    assert "cancel-in-progress: false" in text and "timeout-minutes" in text
    import re

    for line in text.splitlines():
        if "uses:" in line:
            assert re.search(r"@[0-9a-f]{40}\b", line)


def test_the_check_is_not_red_because_of_its_own_earlier_failure():
    runs = [run("Health Check", 10, "failure", 1), run("CI", 5, "success", 2)]
    assert [item["name"] for item in hc.evaluate_red(runs, set())] == ["red: CI"]


def test_renamed_numbered_and_deleted_workflows_do_not_stay_red(monkeypatch):
    now = hc.datetime(2026, 12, 24, 12, tzinfo=hc.timezone.utc)
    rows = [("Graph Update #1", 7, "failure", "10"), ("Graph Update #2", 7, "success", "11"),
            ("Deleted", 8, "failure", "09"), ("CI", 9, "failure", "11")]
    runs = [{"id": i, "name": n, "workflow_id": w, "conclusion": c, "created_at": f"2026-12-24T{h}:00:00Z", "event": "push"}
            for i, (n, w, c, h) in enumerate(rows)]
    monkeypatch.setattr(hc, "read_runs", lambda *args: runs)
    monkeypatch.setattr(hc, "current_workflows", lambda repo: {7, 9})
    monkeypatch.setattr(hc, "sync_issue", lambda *args: "none")
    checks, _ = hc.run({"repo": "o/r", "owner_mention": "o"}, now, [], True)
    assert [c["name"] for c in checks if not c["ok"]] == ["red: CI"]
