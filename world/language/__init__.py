"""The language of programs. Contract: WORLD_SPECIFICATION.md in ecooorg/Aether, section 4."""

from world.language.reader import LANGUAGE_VERSION, Program, ProgramError, expand, read, size, write
from world.language.reference import Failure, Outcome, evaluate

__all__ = [
    "LANGUAGE_VERSION",
    "Failure",
    "Outcome",
    "Program",
    "ProgramError",
    "evaluate",
    "expand",
    "read",
    "size",
    "write",
]
