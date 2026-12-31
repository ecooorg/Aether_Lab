from pathlib import Path

from island import proposed, proposer
from island.run import raised_by

GOOD = """
from collections import Counter

class Change:
    \"\"\"Counts what it is told.\"\"\"

    def note(self, verb, old, new):
        self.tally = Counter([verb])
        super().note(verb, old, new)
"""


def test_a_plain_change_is_let_in():
    assert proposer.check(GOOD) == []


def test_what_reaches_past_the_agent_is_refused():
    for line in ("import os", "from .. import world", "x = open('a')", "print(1)",
                 "class Change:\n    def act(self, s):\n        return self.island.laws",
                 "class Change:\n    y = ().__class__"):
        assert proposer.check(f"class Change:\n    pass\n{line}" if not line.startswith("class") else line), line


def test_every_kept_change_passes_the_check():
    for path in Path(proposed.__file__).parent.glob("*.py"):
        if path.name != "__init__.py":
            assert proposer.check(path.read_text(encoding="utf-8")) == [], path.name


def test_the_prompt_shows_the_agent_and_not_the_laws():
    text = proposer.prompt("understanding")
    assert "class Ideas(Third)" in text and "file island/world.py" not in text and "file island/judge.py" not in text
    assert proposer.extract("a\n```python\nx = 1\n```\n") == "x = 1\n"


def test_a_change_lives_before_the_parts(tmp_path, monkeypatch):
    (tmp_path / "trialchange.py").write_text("class Change:\n    waits = 7\n", encoding="utf-8")
    monkeypatch.setattr(proposed, "__path__", [str(tmp_path)])
    agent = raised_by("changed.trialchange.ideas.hard+kin")(1)
    assert agent.waits == 7 and agent.parts == {"hard", "kin"}
    assert type(agent).__name__ == "trialchange"
