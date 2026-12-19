def duplicates_sorted(values):
    seen = set()
    result = []
    for value in values:
        if value not in seen:
            seen.add(value)
        else:
            if value not in result:
                result.append(value)
    result.sort()
    return result
