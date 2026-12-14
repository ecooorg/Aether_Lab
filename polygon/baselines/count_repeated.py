def count_repeated(values: list[int]) -> int:
    """How many distinct values occur more than once. Baseline uses slow list membership tests."""
    seen: list[int] = []
    result: list[int] = []
    for value in values:
        if value not in seen:
            seen.append(value)
        else:
            if value not in result:
                result.append(value)
    return len(result)
