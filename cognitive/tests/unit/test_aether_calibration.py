import json

from ace.shadow.aether_calibration import load_history, walk_forward


def _archive(tmp_path, history):
    path = tmp_path / "trial.json"
    path.write_text(json.dumps({"attempt_history": history}), encoding="utf-8")
    return path


def test_walk_forward_scores_only_featured_attempts_after_the_first(tmp_path):
    feat = {"target": "src/a.ts", "metric_id": "M-05"}
    history = [{"status": "rolled_back"}, *({"status": "test_validated", "features": feat} for _ in range(6)),
               {"status": "rolled_back", "features": feat}]
    result = walk_forward(load_history(_archive(tmp_path, history)))
    assert result["scored"] == 7 and result["mode"] == "shadow"
    assert result["brier_ace"] < result["brier_base"] and result["better_than_base"]


def test_unreadable_or_malformed_archive_fails_closed(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{", encoding="utf-8")
    assert load_history(bad) == [] and load_history(tmp_path / "missing.json") == []
    assert walk_forward([]) == {"schema": "ace-aether-calibration@1", "scored": 0}
