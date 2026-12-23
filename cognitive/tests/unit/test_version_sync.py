import re
import tomllib
from pathlib import Path

import ace
from ace import versioning

ROOT = Path(__file__).resolve().parents[2]


def test_the_version_has_one_source_and_every_document_agrees():
    assert re.fullmatch(r"\d+\.\d+\.\d+", ace.__version__)
    assert [name for name, _ in versioning.CARRIERS] == ["README.md"]
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert "version" not in project["project"] and project["project"]["dynamic"] == ["version"]
    assert project["tool"]["setuptools"]["dynamic"]["version"] == {"attr": "ace.__version__"}
    assert versioning.check() == [], versioning.check()


def test_write_repairs_a_lagging_document_and_never_touches_the_changelog(tmp_path):
    for name, _ in versioning.CARRIERS + [versioning.CHANGELOG]:
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text((ROOT / name).read_text(encoding="utf-8"), encoding="utf-8")
    readme = tmp_path / "README.md"
    readme.write_text(readme.read_text(encoding="utf-8").replace(f"## ACE package version {ace.__version__}", "## ACE package version 0.1.0"), encoding="utf-8")
    assert any("README.md" in problem for problem in versioning.check(tmp_path))
    changelog_before = (tmp_path / "CHANGELOG.md").read_text(encoding="utf-8")
    assert versioning.write(tmp_path) == ["README.md"]
    assert versioning.check(tmp_path) == []
    assert (tmp_path / "CHANGELOG.md").read_text(encoding="utf-8") == changelog_before


def test_infrastructure_doc_lists_every_workflow():
    """Audit 2026-12-13: the infrastructure document described a state months old. Every workflow file must be named in it."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    text = (root / "docs" / "ACE_GITHUB_INFRASTRUCTURE.md").read_text(encoding="utf-8")
    missing = [path.name for path in sorted((root / ".github" / "workflows").glob("*.yml")) if path.name not in text]
    assert not missing, f"not described in docs/ACE_GITHUB_INFRASTRUCTURE.md: {missing}"
    assert "have not run on GitHub" not in text
