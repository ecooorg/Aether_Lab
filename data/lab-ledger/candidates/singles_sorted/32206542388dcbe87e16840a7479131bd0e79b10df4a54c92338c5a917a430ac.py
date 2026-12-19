def singles_sorted(values):
    seen = set()
    repeated = set()
    for value in values:
        if value not in seen:
            seen.add(value)
        else:
            if value not in repeated:
                repeated.add(value)
    result = []
    for value in seen:
        if value not in repeated:
            result.append(value)
    result.sort()
    return result
