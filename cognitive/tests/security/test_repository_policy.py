"""Static checks on the repository itself: workflows, permissions and secrets."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = {p.name: p.read_text(encoding="utf-8") for p in (ROOT / ".github/workflows").glob("*.yml")}
PINNED = re.compile(r"uses:\s*[\w.-]+/[\w.-]+@[0-9a-f]{40}\b")


def test_there_are_workflows():
    assert {"ace_ci.yml", "ace_experiment.yml", "ace_finalize_ledger.yml"} <= set(WORKFLOWS)


@pytest.mark.parametrize("name", sorted(WORKFLOWS))
def test_actions_are_pinned_to_a_commit_sha(name):
    for line in WORKFLOWS[name].splitlines():
        if "uses:" in line and not line.strip().startswith("#"):
            assert PINNED.search(line), f"{name}: unpinned action: {line.strip()}"


@pytest.mark.parametrize("name", sorted(WORKFLOWS))
def test_every_workflow_declares_minimal_permissions(name):
    text = WORKFLOWS[name]
    assert "permissions:" in text, name
    assert "pull_request_target" not in text



@pytest.mark.parametrize("name", sorted(WORKFLOWS))
def test_no_sleep_loops_or_credentials(name):
    text = WORKFLOWS[name]
    if name != "ace_watchdog.yml":  # owner exception 2026-12-13: the watchdog's single bounded wait; no secrets, no write access
        assert not re.search(r"\bsleep\s+\d", text)
    else:
        assert len(re.findall(r"\bsleep\s+\d", text)) == 1 and "while " not in text and "until " not in text
    for forbidden in ("GEMINI", "OPENAI", "ANTHROPIC", "API_KEY"):
        assert forbidden not in text


def test_only_the_finalizer_can_write_to_the_repository():
    for name, text in WORKFLOWS.items():
        writes = "contents: write" in text
        assert writes == (name in {"ace_finalize_ledger.yml", "ace_compact_ledger.yml", "archive_workflow_logs.yml"}), name


def test_experiment_workflow_cannot_write_and_does_not_keep_ledger_credentials():
    text = WORKFLOWS["ace_experiment.yml"]
    assert "contents: write" not in text and "persist-credentials: false" in text
    assert ".git" in text  # the read-only ledger clone is stripped of its git metadata


def test_finalizer_trusts_code_from_main_and_checks_the_producer():
    text = WORKFLOWS["ace_finalize_ledger.yml"]
    assert "ace_experiment.yml" in text and "workflow_dispatch" in text
    assert "ref: main" in text
    assert "gh workflow run ace_conductor.yml" in text and "force=false" in text and "force=true" not in text
    assert '"completed success"' in text and "nothing is recorded" in text  # a producer that ended without success is refused
    assert "gh run watch" in text  # it waits until the producer is COMPLETED
    assert not re.search(r'"in_progress |queued "', text)  # a running or queued producer is never accepted
    assert text.count('"completed success"') >= 3  # checked after the wait, before the ledger is touched and before the push


def test_no_secrets_are_committed():
    pattern = re.compile(r"(AIza[0-9A-Za-z_-]{30,}|ghp_[0-9A-Za-z]{30,}|github_pat_[0-9A-Za-z_]{30,}|sk-[0-9A-Za-z]{30,}|BEGIN (RSA |EC )?PRIVATE KEY)")
    for path in ROOT.rglob("*"):
        if path.is_file() and ".git" not in path.parts and path.suffix in {".py", ".md", ".yml", ".json", ".toml", ".txt"}:
            assert not pattern.search(path.read_text(encoding="utf-8", errors="ignore")), path
