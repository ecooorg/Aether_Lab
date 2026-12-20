def singles_sorted(values):
    repeated = set()
    seen = set()
    result = []
    for value in values:
        if value not in repeated:
            repeated.add(value)
        else:
            seen.add(value)
    for value in repeated:
        if value not in seen:
            result.append(value)
    result.sort()
    return result
