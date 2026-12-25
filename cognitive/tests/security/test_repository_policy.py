"""Static checks on the package: no committed secrets."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_no_secrets_are_committed():
    pattern = re.compile(r"(AIza[0-9A-Za-z_-]{30,}|ghp_[0-9A-Za-z]{30,}|github_pat_[0-9A-Za-z_]{30,}|sk-[0-9A-Za-z]{30,}|BEGIN (RSA |EC )?PRIVATE KEY)")
    for path in ROOT.rglob("*"):
        if path.is_file() and ".git" not in path.parts and path.suffix in {".py", ".md", ".yml", ".json", ".toml", ".txt"}:
            assert not pattern.search(path.read_text(encoding="utf-8", errors="ignore")), path
