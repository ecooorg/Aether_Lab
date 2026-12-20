def duplicates_sorted(values: list[int]) -> list[int]:
    seen = set()
    result = set()
    for value in values:
        if value not in seen:
            seen.add(value)
        else:
            result.add(value)
    return sorted(list(result))
