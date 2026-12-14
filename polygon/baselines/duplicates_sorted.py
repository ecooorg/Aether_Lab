def duplicates_sorted(values: list[int]) -> list[int]:
    """Sorted distinct values that occur more than once. Baseline uses slow list membership tests."""
    seen: list[int] = []
    result: list[int] = []
    for value in values:
        if value not in seen:
            seen.append(value)
        else:
            if value not in result:
                result.append(value)
    result.sort()
    return result
