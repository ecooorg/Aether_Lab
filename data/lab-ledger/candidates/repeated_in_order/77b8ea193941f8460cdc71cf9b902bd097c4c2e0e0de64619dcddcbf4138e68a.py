def repeated_in_order(values):
    seen = set()
    result = []
    done = set()
    for value in values:
        if value not in seen:
            seen.add(value)
        else:
            if value not in done:
                done.add(value)
                result.append(value)
    return result
