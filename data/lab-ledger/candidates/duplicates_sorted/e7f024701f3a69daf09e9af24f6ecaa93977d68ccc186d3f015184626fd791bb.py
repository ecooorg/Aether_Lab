def duplicates_sorted(values):
    seen = set()
    result = set()
    for value in values:
        if value not in seen:
            seen.add(value)
        else:
            if value not in result:
                result.add(value)
    return sorted(result)
