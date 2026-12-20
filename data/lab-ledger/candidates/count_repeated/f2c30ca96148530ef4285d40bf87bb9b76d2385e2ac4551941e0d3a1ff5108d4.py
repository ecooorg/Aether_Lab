def count_repeated(values):
    seen = set()
    result = set()
    for value in values:
        if value not in seen:
            seen.add(value)
        else:
            result.add(value)
    return len(list(result))
