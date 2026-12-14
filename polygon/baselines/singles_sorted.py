def singles_sorted(values: list[int]) -> list[int]:
    """Sorted values that occur exactly once. Baseline uses slow list membership tests."""
    seen: list[int] = []
    repeated: list[int] = []
    for value in values:
        if value not in seen:
            seen.append(value)
        else:
            if value not in repeated:
                repeated.append(value)
    result: list[int] = []
    for value in seen:
        if value not in repeated:
            result.append(value)
    result.sort()
    return result
