"""Archive scope: bot branches are never snapshotted (a dependabot snapshot copied the whole repository, 227 MB)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ops" / "data-archive"))

import archive_data  # noqa: E402


def test_bot_and_disposable_branches_are_skipped():
    for name in ("dependabot/pip/cognitive/pytest-9.0.3", "aether-test-evolution/x", "aether-drill/y"):
        assert name.startswith(archive_data.DISPOSABLE)
