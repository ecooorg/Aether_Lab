"""A half's own proposal becomes a promise only under the Lab's rules (development plan, step 05.3)."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from world.compare import submit
from world.formats import FormatError

ROOT = Path(__file__).parents[1]
GOOD = {"schema": "world-proposal@1", "question": "Does it help?", "change": "One thing.", "measure": "matches",
        "chance": 0.4}
SHA = {"champion": "a" * 40, "challenger": "b" * 40, "other_half": "c" * 40, "lab": "d" * 40}


def half(tmp_path: Path, proposal=GOOD, challenger="x = 2\n") -> Path:
    root = tmp_path / "genesis"
    for side, code in (("champion", "x = 1\n"), ("challenger", challenger)):
        (root / side / "solver").mkdir(parents=True)
        (root / side / "solver" / "__init__.py").write_text(code, encoding="utf-8")
        (root / side / "VERSION.json").write_text(json.dumps({"language": "2", "board": "1"}), encoding="utf-8")
    (root / "journal").mkdir()
    if proposal is not None:
        (root / "challenger" / "PROPOSAL.json").write_text(json.dumps(proposal), encoding="utf-8")
    return root


def test_a_good_proposal_is_taken_and_the_lab_chooses_the_terms(tmp_path):
    proposal = submit.proposal_of(half(tmp_path))
    record = submit.promise(proposal, [], "cmp-0001", lately=0, **SHA)
    assert record["source"] == "own" and record["set"] == "tuning-a" and record["verdict"] is None
    assert (record["seeds"], record["budget"], record["sessions"]) == ([1, 2, 3, 4, 5], 10**9, 10)
    done = [{**record, "verdict": "lost", "challenger": "e" * 40}]
    assert submit.promise(proposal, done, "cmp-0002", lately=1, **SHA)["set"] == "tuning-c"


@pytest.mark.parametrize(("changes", "reason"), [
    ({"challenger": "x = 1\n"}, "changes nothing"),
    ({"proposal": None}, "no proposal"),
])
def test_a_bad_challenger_is_refused(tmp_path, changes, reason):
    with pytest.raises(submit.Refused, match=reason):
        submit.proposal_of(half(tmp_path, **changes))


def test_the_half_cannot_choose_the_set_or_bring_tests(tmp_path):
    with pytest.raises(FormatError):
        submit.proposal_of(half(tmp_path, proposal={**GOOD, "set": "final"}))
    root = half(tmp_path / "two")
    (root / "challenger" / "tests").mkdir()
    (root / "challenger" / "tests" / "test_me.py").write_text("", encoding="utf-8")
    with pytest.raises(submit.Refused, match="may not bring"):
        submit.proposal_of(root)


def test_one_at_a_time_two_a_week_and_never_twice(tmp_path):
    proposal = submit.proposal_of(half(tmp_path))
    record = submit.promise(proposal, [], "cmp-0001", lately=0, **SHA)
    with pytest.raises(submit.Refused, match="open"):
        submit.promise(proposal, [record], "cmp-0002", lately=1, **SHA)
    with pytest.raises(submit.Refused, match="a week"):
        submit.promise(proposal, [], "cmp-0002", lately=2, **SHA)
    with pytest.raises(submit.Refused, match="already"):
        submit.promise(proposal, [{**record, "verdict": "lost"}], "cmp-0002", lately=1, **SHA)


def test_the_command_writes_the_promise_from_the_commits(tmp_path):
    root = half(tmp_path)
    other = tmp_path / "reverse"
    (other / "champion").mkdir(parents=True)
    (other / "champion" / "a.py").write_text("", encoding="utf-8")
    (other / "journal").mkdir()
    (other / "journal" / "cmp-0007.json").write_text("{}", encoding="utf-8")
    for repository in (root, other):
        save = ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "x"]
        for words in (["init", "-q"], ["add", "."], save):
            subprocess.run(["git", "-C", str(repository), *words], check=True)
    command = [sys.executable, "-m", "world.compare.submit", "--half", "genesis", "--genesis", str(root),
               "--reverse", str(other), "--lab", str(ROOT)]
    assert subprocess.check_output(command, cwd=ROOT, text=True).strip() == "cmp-0008"
    assert json.loads((root / "journal" / "cmp-0008.json").read_text())["source"] == "own"
    again = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    assert again.returncode != 0 and "open" in again.stderr
