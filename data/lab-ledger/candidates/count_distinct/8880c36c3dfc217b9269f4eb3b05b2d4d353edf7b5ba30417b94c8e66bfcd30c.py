def count_distinct(values: list[int]) -> int:
    result: list[int] = set(values)
    return len(result)
