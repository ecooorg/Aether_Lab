from pathlib import Path
import tomllib

import ace

ROOT = Path(__file__).resolve().parents[3]


def test_ace_version_is_read_from_repository_root_version():
    expected = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    assert ace.__version__ == expected


def test_cognitive_package_metadata_derives_from_ace_version():
    project = tomllib.loads((ROOT / "cognitive" / "pyproject.toml").read_text(encoding="utf-8"))
    assert project["project"].get("dynamic") == ["version"]
    assert project["tool"]["setuptools"]["dynamic"]["version"] == {"attr": "ace.__version__"}
