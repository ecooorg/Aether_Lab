"""Aether Lab polygon: a neutral proving ground shared by Aether_Reverse and Aether_Genesis.

The lab owns tasks, the evaluator, the isolation of candidate execution and the evidence ledger. It contains no copy of
either project's code. Projects submit candidates through a fixed contract and receive evidence; the lab never promotes
anything into a project.
"""


from pathlib import Path

__version__ = (Path(__file__).resolve().parents[1] / "VERSION").read_text(encoding="utf-8").strip()
