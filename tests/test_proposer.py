"""L2: Gemini client policy, strategy selection and the proposer session (no network)."""

import io
import json
import os
import random
import urllib.error

import pytest

from polygon import evaluate, evidence, gemini, propose, publish, strategy, submission

FAST = "def unique_sorted(values):\n    return sorted(set(values))\n"
CONFIG = {
    "schema": "lab-conductor@1",
    "enabled": True,
    "experiments_per_session": 3,
    "min_gap_minutes": 60,
    "saturation_window": 4,
    "max_requests_per_session": 30,
    "intake_per_project": 6,
    "max_failure_streak": 3,
    "max_sessions_per_24h": 60,
}


def reply(text):
    return {"candidates": [{"content": {"parts": [{"text": text}]}}], "usageMetadata": {"totalTokenCount": 7}}


def http_error(code):
    return urllib.error.HTTPError("u", code, "x", {}, io.BytesIO(b""))


def test_client_rotates_keys_on_429_falls_back_to_the_second_model_and_never_leaks_keys():
    calls = []

    def transport(url, body, key):
        calls.append((url.split("/models/")[1].split(":")[0], key))
        if len(calls) <= 3:
            raise http_error(429)
        return reply("```python\n" + FAST + "```")

    client = gemini.Client(["k1", "k2", "k3"], transport, sleep=lambda s: None)
    assert client.complete("p", offset=1) == FAST
    assert [k for _, k in calls[:3]] == ["k2", "k3", "k1"]  # rotation starts at the offset
    assert calls[3][0] == gemini.MODELS[1] and client.usage["fallback_model"] == 1
    assert client.usage["http_429"] == 3 and "k1" not in json.dumps(client.usage)


def test_client_stops_on_auth_errors_and_without_keys():
    client = gemini.Client(["k1", "k2"], lambda u, b, k: (_ for _ in ()).throw(http_error(403)), sleep=lambda s: None)
    with pytest.raises(gemini.GeminiError) as error:
        client.complete("p")
    assert error.value.kind == "stop" and client.usage["requests"] == 1
    with pytest.raises(gemini.GeminiError):
        gemini.Client([], lambda u, b, k: reply("x")).complete("p")


def test_key_names_cover_the_ten_secrets(monkeypatch):
    for name in gemini.KEY_NAMES:
        monkeypatch.setenv(name, "same" if name.endswith("_9") else name.lower())
    monkeypatch.setenv("GEMINI_API_KEY_8", "same")
    assert len(gemini.KEY_NAMES) == 10 and len(gemini.keys()) == 9  # duplicates dropped


def test_strategy_fitness_counts_novel_only_and_caps_the_share():
    genome = strategy.SEEDS[1]
    info = {"id": strategy.strategy_id(genome), "genome": genome}
    records = [
        {"verdict": "accepted", "novel": True, "generator": {"strategy": info}},
        {"verdict": "accepted", "novel": False, "generator": {"strategy": info}},
        {"verdict": "refused", "novel": False, "generator": {"strategy": info}},
    ]
    row = strategy.stats(records)[info["id"]]
    assert (row["trials"], row["accepted"], row["novel"]) == (2, 2, 1)
    other = strategy.SEEDS[0]
    table = {
        info["id"]: {"genome": genome, "trials": 300, "novel": 290},
        strategy.strategy_id(other): {"genome": other, "trials": 10, "novel": 0},
    }
    for seed in range(60):
        picked = strategy.choose(table, random.Random(seed))
        if picked["how"] == "thompson":
            assert picked["id"] != info["id"]


def test_a_saturated_task_is_not_chosen_and_all_saturated_means_idle():
    records = [{"task": {"id": "unique_sorted"}, "verdict": "rejected", "novel": False}] * 4
    table = propose.task_table(records, 4)
    assert table["unique_sorted"]["saturated"] and not table["dedupe_stable"]["saturated"]
    assert all(propose.choose_task(table, random.Random(s)) != "unique_sorted" for s in range(30))
    for row in table.values():
        row["saturated"] = True
    assert propose.choose_task(table, random.Random(1)) is None


def test_session_skips_known_solutions_repairs_once_and_writes_valid_submissions(tmp_path):
    ledger_dir = tmp_path / "ledger"
    fresh = evidence.Ledger(tmp_path / "fresh.jsonl")
    known = submission.parse(
        {
            "schema": submission.SCHEMA,
            "project": "lab",
            "project_sha": "0" * 40,
            "task": "unique_sorted",
            "source": FAST,
            "generator": {"kind": "reference"},
        }
    )
    evaluate.evaluate(known, fresh)
    sources = tmp_path / "sources" / "unique_sorted"
    sources.mkdir(parents=True)
    (sources / f"{known.candidate_sha256}.py").write_text(FAST)
    ledger_dir.mkdir()
    publish.merge(ledger_dir / "missing.jsonl", fresh.path, ledger_dir / "evidence.jsonl")
    publish.store_sources(ledger_dir / "evidence.jsonl", tmp_path / "sources", ledger_dir / "candidates")

    answers = iter([FAST, "import os\n", "def dedupe_stable(values):\n    return list(values)\n"] * 4)

    def transport(url, body, key):
        prompt = json.loads(body)["contents"][0]["parts"][0]["text"]
        text = next(answers)
        if "unique_sorted" in prompt and "Task: Sorted unique" in prompt:
            text = FAST
        return reply(text)

    config = dict(CONFIG, experiments_per_session=6)
    log = propose.run_session(ledger_dir, tmp_path / "out", "s1", gemini.Client(["k"], transport), config)
    outcomes = [e["outcome"] for e in log["experiments"]]
    assert "submitted" not in [e["outcome"] for e in log["experiments"] if e["task"] == "unique_sorted"]
    for path in (tmp_path / "out").glob("submission-*.json"):
        parsed = submission.parse(json.loads(path.read_text()))
        assert parsed.project == "lab" and parsed.generator["kind"] == "model"
        assert strategy.valid(parsed.generator["strategy"]["genome"])
    assert log["usage"]["requests"] >= len(outcomes)
    assert (tmp_path / "out" / "session.json").exists()


def test_committed_conductor_configuration_is_valid():
    config = propose.load_config()
    assert config["min_gap_minutes"] == 60 and config["enabled"] is True


def test_intake_takes_new_project_files_once_ignores_foreign_ones_and_caps(tmp_path):
    from polygon import collect

    folder = tmp_path / "projects" / "aether_genesis" / "submissions"
    folder.mkdir(parents=True)
    good = {
        "schema": submission.SCHEMA,
        "project": "aether_genesis",
        "project_sha": "b" * 40,
        "task": "count_distinct",
        "source": "def count_distinct(values):\n    return len(set(values))\n",
        "generator": {"kind": "search"},
    }
    (folder / "a.json").write_text(json.dumps(good))
    (folder / "b.json").write_text(json.dumps(dict(good, project="aether_reverse")))  # claims another project
    (folder / "c.json").write_text(json.dumps(dict(good, task="unique_sorted")))
    for path in folder.iterdir():  # one run: taken in name order
        os.utime(path, (1_000, 1_000))
    intake = tmp_path / "intake.json"
    report = collect.collect(tmp_path / "projects", intake, tmp_path / "out", cap=2, verify=lambda r, s: True)
    assert len(report["taken"]["aether_genesis"]) == 2 and report["ignored"]["aether_genesis"] == 1
    collect.merge_intake(intake, report)
    again = collect.collect(tmp_path / "projects", intake, tmp_path / "out2", cap=5, verify=lambda r, s: True)
    assert len(again["taken"]["aether_genesis"]) == 1  # only the file not taken before
    files = list((tmp_path / "out").glob("project-*.json")) + list((tmp_path / "out2").glob("project-*.json"))
    assert len(files) == 2
    assert all(submission.parse(json.loads(f.read_text())).project == "aether_genesis" for f in files)


def test_intake_takes_the_newest_run_first(tmp_path):
    """With a backlog an agent otherwise gets every verdict many hours late, on behavior it no longer has."""
    from polygon import collect

    folder = tmp_path / "projects" / "aether_reverse" / "submissions"
    folder.mkdir(parents=True)
    for name, task, made in (("a", "count_distinct", 1_000), ("z", "unique_sorted", 2_000)):
        source = f"def {task}(values):\n    return len(values)\n"
        document = {"schema": submission.SCHEMA, "project": "aether_reverse", "project_sha": "b" * 40}
        document |= {"task": task, "source": source, "generator": {"kind": "search"}}
        (folder / f"{name}.json").write_text(json.dumps(document))
        os.utime(folder / f"{name}.json", (made, made))
    collect.collect(tmp_path / "projects", tmp_path / "i.json", tmp_path / "out", cap=1, verify=lambda r, s: True)
    (taken,) = (tmp_path / "out").glob("project-*.json")
    assert json.loads(taken.read_text())["task"] == "unique_sorted"


def test_task_export_is_complete_data():
    from polygon import export, generated, tasks, varied

    data = export.build()
    assert set(data["tasks"]) == tasks.open_ids([]) and data["locked_levels"] == 3 * (
        14 + len(varied.FAMILIES) + generated.active_count()
    )
    item = data["tasks"]["unique_sorted"]
    assert "def unique_sorted(" in item["baseline"] and ["result", "append"] in item["methods"]


def test_conductor_stop_rules():
    from datetime import UTC, datetime, timedelta

    from polygon import conductor

    now = datetime(2026, 12, 15, 12, tzinfo=UTC)

    def run(i, conclusion="success", status="completed", hours=1.0):
        created = (now - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
        return {"id": i, "status": status, "conclusion": conclusion, "created_at": created}

    config = dict(propose.load_config())
    assert conductor.decide(config, [run(1)], now)["dispatch"] is True
    failing = [run(i, "failure", hours=i) for i in range(1, 4)]
    assert conductor.decide(config, failing, now)["dispatch"] is False
    assert conductor.decide(config, [run(9, hours=0.1)] + failing, now)["dispatch"] is True  # a success ends the streak
    assert (
        conductor.decide(config, [run(5, status="queued", conclusion=None), run(6)], now, current_id=6)["dispatch"]
        is False
    )
    busy = [run(i, hours=0.2) for i in range(100, 100 + config["max_sessions_per_24h"])]
    assert conductor.decide(config, busy, now)["delay_minutes"] == 2 * config["min_gap_minutes"]
    assert conductor.decide(dict(config, enabled=False), [], now)["dispatch"] is False
