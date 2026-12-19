def unique_sorted(values: list[int]) -> list[int]:
    result = list(set(values))
    result.sort()
    return result
