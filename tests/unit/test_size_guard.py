import json

import pytest

from ace.memory.serialization import MAX_JSON_BYTES, SchemaError, read_json


def test_a_world_model_above_the_old_two_megabyte_guard_is_readable(tmp_path):
    path = tmp_path / "world_model.json"
    path.write_text(json.dumps({"pad": "x" * 2_500_000}), encoding="utf-8")
    assert read_json(path)["pad"].startswith("x")


def test_a_file_above_the_guard_is_still_refused(tmp_path):
    path = tmp_path / "huge.json"
    path.write_bytes(b" " * (MAX_JSON_BYTES + 1))
    with pytest.raises(SchemaError, match="too large"):
        read_json(path)
