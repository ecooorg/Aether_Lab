def count_repeated(values):
    result = set()
    seen = []
    for value in values:
        if value not in result:
            result.add(value)
        else:
            if value not in seen:
                seen.append(value)
    return len(seen)
