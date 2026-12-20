def singles_sorted(values):
    seen = set()
    repeated = set()
    result = []
    for value in values:
        if value not in seen:
            seen.add(value)
        else:
            if value not in repeated:
                repeated.add(value)
    for value in seen:
        if value not in repeated:
            result.append(value)
    result.sort()
    return result
