"""The twin experiment's history is added once per record."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ops"))
import twin_history  # noqa: E402


def test_a_record_is_kept_once() -> None:
    first = twin_history.merge("", [{"id": "a", "outcome": "rejected"}])
    again = twin_history.merge(first, [{"id": "a", "outcome": "rejected"}, {"id": "b"}])
    assert [json.loads(line)["id"] for line in again.splitlines()] == ["a", "b"]
