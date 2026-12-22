from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


def test_self_improvement_mirror_is_complete_and_traceable() -> None:
    registry = json.loads((DOCS / "SELF_IMPROVEMENT_REQUIREMENTS.json").read_text(encoding="utf-8"))
    requirements = registry["requirements"]
    ids = [item["id"] for item in requirements]
    assert len(ids) == 17
    assert len(ids) == len(set(ids))
    for item in requirements:
        assert item["status"] == "normative"
        expected_scope = (
            ["genesis", "reverse"]
            if item["id"] != "SIS-017"
            else ["genesis", "reverse", "lab", "aether-data"]
        )
        assert item["applies_to"] == expected_scope
        assert (ROOT / item["source"]).is_file()

    manifest = json.loads((DOCS / "SELF_IMPROVEMENT_SYNC.json").read_text(encoding="utf-8"))
    assert manifest["repositories"] == [
        "ecooorg/Aether_Genesis",
        "ecooorg/Aether_Reverse",
        "ecooorg/Aether_Lab",
        "ecooorg/Aether-data",
    ]
    assert manifest["shared_core"]["version"] == "v6"
    assert manifest["shared_core"]["sha256"] == (
        "3285243bb677b3486cef46885b38f257a60b9e3e9dc568b15c5b770929fca900"
    )

    matrix = (DOCS / "SELF_IMPROVEMENT_TRACEABILITY_MATRIX.md").read_text(encoding="utf-8")
    assert all(f"SIS-{number:03d}" in matrix for number in range(1, 18))
    assert all(name in matrix for name in ("Genesis", "Reverse", "Lab", "Aether-data"))

    index = (DOCS / "INDEX.md").read_text(encoding="utf-8")
    for path in manifest["shared_files"]:
        assert (ROOT / path).is_file()
        assert Path(path).name in index


def test_lab_docs_describe_private_operational_stores_and_public_data_boundary():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    readme = (root / "data" / "README.md").read_text(encoding="utf-8")
    index = (root / "docs" / "INDEX.md").read_text(encoding="utf-8")
    project = (root / "README.md").read_text(encoding="utf-8")
    assert "Aether-data/lab/lab-ledger/" in readme
    assert "ops/store.py" in readme
    assert "Aether-data is the private operational data and archival store" in index
    assert "data/lab-ledger/" not in project
