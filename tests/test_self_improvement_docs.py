from __future__ import annotations

import hashlib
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
    assert manifest["schema_version"] == "1.2.0"
    assert manifest["canonical_source"]["repository"] == "ecooorg/Aether"
    assert manifest["canonical_source"]["mirror_repositories"] == manifest["repositories"]
    lock = json.loads((ROOT / "AETHER_SYNC_LOCK.json").read_text(encoding="utf-8"))
    assert manifest["shared_core"] == lock["shared_core"]
    assert manifest["ai_only_contract"] == lock["ai_only_contract"]
    for relative, digest in lock["files"].items():
        assert hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() == digest, relative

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
    project = (root / "AGENTS.md").read_text(encoding="utf-8")
    assert "`lab/lab-ledger/`" in readme
    assert "`data/lab-ledger/`" in readme
    assert "working copies only" in readme
    assert not (root / "archive").exists()
    assert "archive/superseded-docs/Aether_Lab/" in index
    assert "ops/store.py" in readme
    assert "Aether-data is the private operational data and archival store" in index
    assert not (root / "README.md").exists()
    assert "AI-only development and documentation contract" in project
    agents = (root / "AGENTS.md").read_text(encoding="utf-8")
    assert "not a public raw URL" in agents
    assert "AETHER_LAB_LEDGER_DIR" in agents
    assert "ECOOORG_DATA_TOKEN" in agents
    assert "no public raw-URL fallback exists" in agents


def test_the_retired_twin_stage_cannot_be_restarted_from_here():
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "Do not restart any retired program or process." in agents
    assert "`champion/`, `challenger/`" in agents
    assert not (ROOT / "ops" / "siie").exists()
    assert not (ROOT / "ops" / "twin_history.py").exists()
    workflows = ROOT / ".github" / "workflows"
    assert not list(workflows.glob("siie-*")) and not list(workflows.glob("twin-*"))
    assert not (workflows / "arena.yml").exists()
    architecture = (ROOT / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")
    assert "archive/twin-stage-2026-12-26/" in architecture and "world-compare.yml" in architecture
    for retired in ("ARENA.md", "STRATEGIC_EVOLUTION_INJECTIONS.md"):
        assert not (ROOT / "docs" / retired).exists()


def test_lab_has_one_execution_queue_with_only_the_strategy() -> None:
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    next_doc = (ROOT / "NEXT.md").read_text(encoding="utf-8")
    architecture = (ROOT / "docs" / "ARCHITECTURE.md").read_text(encoding="utf-8")
    ace_readme = (ROOT / "cognitive" / "README.md").read_text(encoding="utf-8")
    assert not (ROOT / "docs" / "PLAN.md").exists()
    assert not (ROOT / "docs" / "CONTINUITY.md").exists()
    assert not list((ROOT / "cognitive").glob("docs/ACE_*.md"))
    assert not (ROOT / "cognitive" / "Aether_Cognitive_Engine_Project_Proposal.md").exists()
    assert "the sole local execution queue" in agents
    assert "The ordered plan is `docs/PLAN.md`" not in agents
    assert "WORLD-07" in next_doc and "Package L6" not in next_doc
    assert "Their tests run in CI, nothing\nstarts them." in architecture
    assert "ACE research is retired" in ace_readme

def test_release_notes_are_not_active_documents() -> None:
    assert not (ROOT / "CHANGELOG.md").exists()
    assert not (ROOT / "cognitive" / "CHANGELOG.md").exists()
