import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("ci_scope", Path(__file__).parent.parent / ".github/scripts/ci_scope.py")
ci_scope = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ci_scope)


def test_only_known_unrelated_paths_skip_the_slow_tests():
    assert not ci_scope.needs_heavy(["ops/data-archive/compact.py", "tests/test_data_compact.py", "VERSION"])
    for path in ("polygon/tasks.py", "cognitive/README.md", "pyproject.toml", "config/x.json", "new_thing.py",
                 "tests/test_ace_bridge.py", ".github/workflows/main.yml", ".github/scripts/ci_scope.py"):
        assert ci_scope.needs_heavy(["ops/store.py", path]), path


def test_decision_compares_with_the_last_successful_run_and_fails_towards_full():
    def api(files, status="ahead"):
        def call(path):
            if "/runs?" in path:
                return {"workflow_runs": [{"head_sha": "base"}]}
            assert path.endswith("compare/base...head")
            return {"status": status, "files": files}

        return call

    docs = [{"filename": "docs/A.md"}]
    assert not ci_scope.decide("push", "o/r", "head", api(docs))
    assert ci_scope.decide("schedule", "o/r", "head", api(docs))
    assert ci_scope.decide("push", "o/r", "head", api(docs, status="diverged"))
    assert ci_scope.decide("push", "o/r", "head", api([{"filename": "docs/A.md", "previous_filename": "polygon/a.py"}]))
    assert ci_scope.decide("push", "o/r", "head", lambda path: {"workflow_runs": []})
