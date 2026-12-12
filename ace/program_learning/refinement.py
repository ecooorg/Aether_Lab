"""Turning a counterexample into the next, stricter specification."""

from __future__ import annotations

from ace.verification.counterexamples import Counterexample

Examples = list[tuple[list[int], int | list[int]]]


def refine(examples: Examples, counterexample: Counterexample) -> Examples:
    """Add the counterexample (with the checker's expected output) unless it is already a specification example."""
    for x, _ in examples:
        if tuple(x) == counterexample.input:
            return examples
    expected = counterexample.expected
    return [*examples, (list(counterexample.input), expected if isinstance(expected, int) else list(expected))]
