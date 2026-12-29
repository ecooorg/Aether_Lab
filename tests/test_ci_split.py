"""Every test file is run by some workflow, also after the slow ones were given their own."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"


def test_what_the_main_check_leaves_out_has_its_own_workflow():
    left_out = re.findall(r"--ignore=(\S+)", (WORKFLOWS / "main.yml").read_text(encoding="utf-8"))
    own = (WORKFLOWS / "tournament-tests.yml").read_text(encoding="utf-8")
    assert left_out == ["tests/test_tournament.py"]
    for path in left_out:
        assert (ROOT / path).is_file()
        assert f"pytest -q {path}" in own and f"- {path}\n" in own
    for source in ("tournament/**", "world/**"):
        assert f"- '{source}'" in own
