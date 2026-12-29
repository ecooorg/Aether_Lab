"""Every prototype has a place in the register: what it is for, which part of the goal, where it stands."""

import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "tournament"
REGISTER = json.loads((ROOT / "register.json").read_text(encoding="utf-8"))
ORGANS = {"memory", "search", "team", "self", "will", "decisions", "world", "control", "shared"}
STATUSES = {"counts", "base", "trial", "rework", "closed", "archived", "control", "shared"}


def built_on(name: str) -> set[str]:
    """Modules of participants that this one imports."""
    tree = ast.parse((ROOT / "participants" / f"{name}.py").read_text(encoding="utf-8"))
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level == 1:
            found |= {node.module} if node.module else {alias.name for alias in node.names}
    return found & set(REGISTER)


def test_no_prototype_without_an_entry_and_no_entry_without_a_prototype():
    present = {name for name, entry in REGISTER.items() if entry["status"] != "archived"}
    assert present == {path.stem for path in (ROOT / "participants").glob("*.py")} - {"__init__"}


def test_every_entry_is_complete():
    for name, entry in REGISTER.items():
        assert set(entry) == {"organ", "goal_part", "status", "for", "next"}, name
        assert entry["organ"] in ORGANS and entry["status"] in STATUSES, name
        assert entry["goal_part"] in {0, 1, 2, 3} and entry["for"] and entry["next"], name


def test_base_is_used_and_closed_is_not():
    used, waiting = set(), [n for n, e in REGISTER.items() if e["status"] not in {"closed", "archived", "base"}]
    while waiting:
        for other in built_on(waiting.pop()) - used:
            used.add(other)
            waiting.append(other)
    for name, entry in REGISTER.items():
        if entry["status"] == "base":
            assert name in used, f"{name} is marked as a base and nothing live is built on it"
        if entry["status"] == "closed":
            assert name not in used, f"{name} is marked closed and something live is built on it"
