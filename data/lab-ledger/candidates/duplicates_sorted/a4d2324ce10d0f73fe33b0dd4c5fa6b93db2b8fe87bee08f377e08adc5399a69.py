def duplicates_sorted(values):
    result = set()
    seen = set()
    for value in values:
        if value not in seen:
            seen.add(value)
        else:
            result.add(value)
    return sorted(result)
