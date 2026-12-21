"""The one contract by which a project hands a candidate to the lab, and the trust policy that decides whether the
lab may execute it. A submission carries no credentials; the lab never writes to the submitting project."""

from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from . import tasks

SCHEMA = "lab-submission@1"
SHA = re.compile(r"^[0-9a-f]{40}$")
GENERATOR_KINDS = ("model", "deterministic_mutation", "search", "reference")
PROJECTS_FILE = Path(__file__).resolve().parents[1] / "config" / "projects.json"


class SubmissionError(ValueError):
    """The submission is malformed or not allowed to execute."""


@dataclass(frozen=True)
class Submission:
    project: str
    project_sha: str
    task_id: str
    source: str
    generator: dict[str, Any]
    parent_sha256: str | None = None
    prediction: float | None = None  # the generator's own probability that the lab accepts this candidate
    provenance: dict[str, Any] | None = None  # added by the lab's intake: repository, ref, commit verified

    @property
    def candidate_sha256(self) -> str:
        return hashlib.sha256(self.source.encode("utf-8")).hexdigest()


def projects() -> dict[str, dict[str, Any]]:
    data = json.loads(PROJECTS_FILE.read_text(encoding="utf-8"))
    if data.get("schema") != "lab-projects@1":
        raise SubmissionError("bad projects file")
    return dict(data["projects"])


def parse(data: object) -> Submission:
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise SubmissionError(f"not a {SCHEMA} document")
    allowed = {
        "schema",
        "project",
        "project_sha",
        "task",
        "source",
        "generator",
        "parent_sha256",
        "prediction",
        "provenance",
    }
    extra = set(data) - allowed
    if extra:
        raise SubmissionError("unknown fields: " + ", ".join(sorted(extra)))
    known = projects()
    if data.get("project") not in known:
        raise SubmissionError("unknown project")
    if not isinstance(data.get("project_sha"), str) or not SHA.match(data["project_sha"]):
        raise SubmissionError("project_sha must be a full 40-hex commit")
    try:
        tasks.get(str(data.get("task")))
    except KeyError as error:
        raise SubmissionError(str(error)) from None
    generator = data.get("generator")
    if not isinstance(generator, dict) or generator.get("kind") not in GENERATOR_KINDS:
        raise SubmissionError("generator.kind must be one of " + ", ".join(GENERATOR_KINDS))
    if not isinstance(data.get("source"), str):
        raise SubmissionError("source must be text")
    parent = data.get("parent_sha256")
    if parent is not None and not (isinstance(parent, str) and re.fullmatch(r"[0-9a-f]{64}", parent)):
        raise SubmissionError("parent_sha256 must be a sha256 hex digest")
    cost = generator.get("cost")
    if cost is not None:
        if not isinstance(cost, dict) or not set(cost) <= {"requests", "tokens", "seconds"}:
            raise SubmissionError("generator.cost may hold only requests, tokens and seconds")
        for key, value in cost.items():
            integral = key in ("requests", "tokens")
            kinds = (int,) if integral else (int, float)
            if isinstance(value, bool) or not isinstance(value, kinds) or not math.isfinite(value) or value < 0:
                raise SubmissionError(
                    f"generator.cost.{key} must be a finite non-negative " + ("integer" if integral else "number")
                )
    prediction = data.get("prediction")
    if prediction is not None:
        value = prediction.get("p_accept") if isinstance(prediction, dict) else None
        if (
            not isinstance(value, int | float)
            or isinstance(value, bool)
            or not math.isfinite(value)
            or not 0.0 <= value <= 1.0
        ):
            raise SubmissionError("prediction.p_accept must be a number from 0 to 1")
        prediction = float(value)
    provenance = data.get("provenance")
    if provenance is not None and not (
        isinstance(provenance, dict) and set(provenance) <= {"repository", "ref", "commit_verified", "file_sha256"}
    ):
        raise SubmissionError("provenance must hold only repository, ref, commit_verified and file_sha256")
    return Submission(
        data["project"],
        data["project_sha"],
        data["task"],
        data["source"],
        dict(generator),
        parent,
        prediction,
        provenance,
    )


def may_execute(submission: Submission) -> tuple[bool, str]:
    """Trust policy: the generator kind must be allowed for the submitting project."""
    allowed = projects()[submission.project]["execute"]
    if submission.generator["kind"] not in allowed:
        return False, f"{submission.project} may not have '{submission.generator['kind']}' candidates executed"
    return True, "allowed"
