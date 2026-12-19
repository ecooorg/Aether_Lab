def singles_sorted(values: list[int]) -> list[int]:
    seen: set[int] = set()
    repeated: set[int] = set()
    for value in values:
        if value not in seen:
            seen.add(value)
        else:
            repeated.add(value)
    result: list[int] = []
    for value in seen:
        if value not in repeated:
            result.append(value)
    result.sort()
    return result
