def singles_sorted(values):
    seen = set()
    repeated = set()
    result = list()
    for value in values:
        if value not in seen:
            seen.add(value)
        else:
            repeated.add(value)
    for value in seen:
        if value not in repeated:
            result.append(value)
    return sorted(result)
