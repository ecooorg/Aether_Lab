def duplicates_sorted(values):
    result = set()
    seen = set()
    for value in values:
        if value not in seen:
            if value not in result:
                result.add(value)
            else:
                seen.add(value)
    return sorted(seen)
