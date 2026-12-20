def first_repeat(values):
    seen = set()
    for value in values:
        if value not in seen:
            seen.add(value)
        else:
            return value
    return 0
