"""The deliberately simple, measurable object that the lab agent may improve."""


def unique_sorted(values: list[int]) -> list[int]:
    """Return sorted unique integers. This baseline intentionally uses a slow algorithm."""
    result: list[int] = []
    for value in values:
        if value not in result:
            result.append(value)
    result.sort()
    return result
