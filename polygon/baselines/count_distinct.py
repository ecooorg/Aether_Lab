def count_distinct(values: list[int]) -> int:
    """Number of distinct values. Baseline builds a list with a slow membership test."""
    result: list[int] = []
    for value in values:
        if value not in result:
            result.append(value)
    return len(result)
