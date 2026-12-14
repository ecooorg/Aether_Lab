def first_repeat(values: list[int]) -> int:
    """The first value whose earlier occurrence was already seen (0 if none). Baseline uses a slow list membership test."""
    seen: list[int] = []
    for value in values:
        if value not in seen:
            seen.append(value)
        else:
            return value
    return 0
