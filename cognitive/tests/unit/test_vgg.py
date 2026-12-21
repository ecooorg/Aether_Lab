import json

from ace.vgg import load_entries, manual_interventions, report


def test_vgg_counts_learning_and_reuse(tmp_path):
    entries = tmp_path / "entries"
    entries.mkdir()
    actions = [{"success": True, "program": "(@top3_desc (map_abs x))", "candidates": 10},
               {"success": True, "program": "(sort x)", "candidates": 30}, {"success": False, "program": None, "candidates": 60}]
    (entries / "000001-1.json").write_text(json.dumps({"payload": {"actions": actions}}), encoding="utf-8")
    (entries / "000002-2.json").write_text("{", encoding="utf-8")
    result = report(load_entries(tmp_path))
    assert (result["entries"], result["learned"], result["learned_by_reuse"]) == (1, 2, 1)
    assert result["by_entry"][0]["candidates_per_learned"] == 50 and result["mode"] == "measurement"
    assert report([])["reuse_share"] is None


def test_only_runs_a_person_started_are_counted_once() -> None:
    user, bot = {"type": "User"}, {"type": "Bot"}
    page = {"workflow_runs": [
        {"id": 1, "name": "ace_conductor", "created_at": "2026-12-12T10:00:00Z", "triggering_actor": user},
        {"id": 2, "name": "ace_experiment", "created_at": "2026-12-12T10:05:00Z", "triggering_actor": bot},
    ]}
    result = manual_interventions([page, page])
    assert result["runs_seen"] == 2
    assert result["manual_per_day"] == {"2026-12-12": 1}
    assert result["manual_per_workflow"] == {"ace_conductor": 1}
