"""The verified skill library. A skill enters only with an accepting decision; files are canonical JSON."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from ace.program_learning.dsl import Program
from ace.verification.acceptance import AcceptanceDecision

from .schema import SKILL_ID, Skill


@dataclass(frozen=True)
class LoadedSkill:
    """What the interpreter needs from a skill: its program."""

    program: Program


class RegistryError(ValueError):
    pass


class SkillRegistry:
    def __init__(self) -> None:
        self.skills: dict[str, Skill] = {}

    def ids(self) -> list[str]:
        return sorted(self.skills)

    def get(self, skill_id: str) -> Skill | None:
        return self.skills.get(skill_id)

    def verified(self) -> dict[str, Skill]:
        return {key: value for key, value in sorted(self.skills.items()) if value.status == "verified"}

    def library(self) -> dict[str, LoadedSkill]:
        """Interpreter view: verified skills only."""
        return {key: LoadedSkill(Program.parse(value.program)) for key, value in self.verified().items()}

    def register(self, skill: Skill, decision: AcceptanceDecision) -> None:
        if not SKILL_ID.match(skill.skill_id):
            raise RegistryError("bad skill id")
        if not decision.accepted or skill.status != "verified":
            raise RegistryError("only an accepted, verified skill can be registered")
        current = self.skills.get(skill.skill_id)
        if current is not None and skill.version <= current.version:
            raise RegistryError("a replacement must have a higher version")
        self.skills[skill.skill_id] = skill

    def texts(self) -> dict[str, str]:
        """Relative path -> file text of every skill, exactly as ``save`` writes it."""
        return {f"skills/{skill_id}.json": json.dumps(skill.to_dict(), indent=2, sort_keys=True) + "\n" for skill_id, skill in self.skills.items()}

    def save(self, root: Path) -> None:
        directory = root / "skills"
        directory.mkdir(parents=True, exist_ok=True)
        for relative, text in self.texts().items():
            (root / relative).write_text(text, encoding="utf-8")

    @staticmethod
    def load(root: Path) -> "SkillRegistry":
        registry = SkillRegistry()
        directory = root / "skills"
        if directory.is_dir():
            for path in sorted(directory.glob("*.json")):
                skill = Skill.from_dict(json.loads(path.read_text(encoding="utf-8")))
                if path.stem != skill.skill_id or not SKILL_ID.match(skill.skill_id):
                    raise RegistryError(f"file name does not match skill id: {path.name}")
                registry.skills[skill.skill_id] = skill
        return registry
