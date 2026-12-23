"""Regression tests for the Genesis controls used by the bidirectional post-check drill."""
from __future__ import annotations

import sys
from pathlib import Path

ARENA = Path(__file__).resolve().parents[1] / "ops" / "arena"
sys.path.insert(0, str(ARENA))
import runner  # noqa: E402


def test_genesis_control_patch_targets_parent_selector() -> None:
    previous = runner.FAMILY
    runner.FAMILY = "genesis"
    try:
        good, bad, _ = runner.CONTROLS["genesis"]
        patch = runner._prior_patch(good, bad)
    finally:
        runner.FAMILY = previous

    assert patch["twin"] == "aether_genesis"
    assert patch["edits"] == [
        {
            "path": "src/aether_genesis/parent_selection.py",
            "find": "def __init__(self, novelty_weight: float = 0.25, neighbors: int = 5)",
            "replace": "def __init__(self, novelty_weight: float = 50.0, neighbors: int = 5)",
        }
    ]
