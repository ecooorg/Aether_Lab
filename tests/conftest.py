from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


@pytest.fixture(scope="session")
def config_data() -> dict:
    return json.loads((ROOT / "experiments/configs/demonstrator.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="session")
def learned(tmp_path_factory, config_data):
    """One full demonstrator run (seed 0) shared by tests: (ledger, delta dir, record)."""
    from ace.cli import build_delta
    from ace.memory.ledger import Ledger

    base = tmp_path_factory.mktemp("learned")
    ledger = Ledger(base / "ledger")
    (base / "ledger").mkdir()
    record = build_delta(config_data, 0, "1001", ledger, base / "delta")
    return ledger, base / "delta", record


@pytest.fixture()
def fresh(tmp_path, learned):
    """A private copy of the delta and an empty ledger, so tests may damage them."""
    import shutil

    ledger_dir = tmp_path / "ledger"
    ledger_dir.mkdir()
    delta = tmp_path / "delta"
    shutil.copytree(learned[1], delta)
    from ace.memory.ledger import Ledger

    return Ledger(ledger_dir), delta
