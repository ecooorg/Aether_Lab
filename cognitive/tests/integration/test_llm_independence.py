"""The learning and evaluation loop must run with every external LLM credential absent and with no network."""

import ast
import json
import os
import socket
from pathlib import Path

import pytest

from ace.cli import main

ROOT = Path(__file__).resolve().parents[2]
CREDENTIAL_HINTS = ("API_KEY", "GEMINI", "OPENAI", "ANTHROPIC", "GOOGLE_", "TOKEN", "SECRET")


@pytest.fixture()
def no_network_no_credentials(monkeypatch):
    for name in list(os.environ):
        if any(hint in name.upper() for hint in CREDENTIAL_HINTS):
            monkeypatch.delenv(name, raising=False)

    def refuse(*_args, **_kwargs):
        raise AssertionError("network access attempted")

    monkeypatch.setattr(socket, "socket", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)


def test_full_learning_loop_without_credentials_or_network(no_network_no_credentials, tmp_path):
    ledger, delta = tmp_path / "ledger", tmp_path / "delta"
    ledger.mkdir()
    config = str(ROOT / "experiments/configs/demonstrator.json")
    assert main(["run-experiment", "--config", config, "--ledger-dir", str(ledger), "--out-dir", str(delta), "--seed", "0", "--run-id", "1"]) == 0
    assert main(["finalize", "--delta", str(delta), "--ledger-dir", str(ledger), "--run-id", "1"]) == 0
    assert main(["validate-state", "--dir", str(ledger)]) == 0
    record = json.loads((delta / "record.json").read_text())
    assert main(["reproduce", "--record", str(delta / "record.json"), "--config", config, "--ledger-dir", str(tmp_path / "empty"),
                 "--out-dir", str(tmp_path / "again")]) == 0
    assert len(record["skills"]) == 6


def test_no_module_of_the_core_imports_a_network_or_llm_library():
    banned = {"socket", "ssl", "http", "urllib", "requests", "httpx", "aiohttp", "openai", "anthropic", "google", "subprocess"}
    for path in list((ROOT / "ace").rglob("*.py")) + list((ROOT / "benchmarks").rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names = [alias.name for alias in node.names] if isinstance(node, ast.Import) else [node.module or ""] if isinstance(node, ast.ImportFrom) else []
            for name in names:
                assert name.split(".")[0] not in banned, f"{path.relative_to(ROOT)} imports {name}"
