def singles_sorted(values):
    repeated = set()
    seen = set()
    for value in values:
        if value not in seen:
            seen.add(value)
        else:
            repeated.add(value)
    result = []
    for value in seen:
        if value not in repeated:
            result.append(value)
    result.sort()
    return result
