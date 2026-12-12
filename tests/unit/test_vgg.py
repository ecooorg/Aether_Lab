import json

from ace.vgg import load_entries, report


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
