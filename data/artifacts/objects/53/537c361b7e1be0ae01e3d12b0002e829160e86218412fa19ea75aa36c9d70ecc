def repeated_in_order(values):
    seen = set()
    done = set()
    result = list()
    for value in values:
        if value not in seen:
            seen.add(value)
        else:
            if value not in done:
                done.add(value)
                result.append(value)
    return result
