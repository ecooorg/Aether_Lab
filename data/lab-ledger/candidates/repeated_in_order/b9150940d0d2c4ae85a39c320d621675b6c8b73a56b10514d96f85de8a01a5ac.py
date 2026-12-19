def repeated_in_order(values):
    done = set()
    seen = set()
    result = list()
    for value in values:
        if value not in done:
            done.add(value)
        else:
            if value not in seen:
                seen.add(value)
                result.append(value)
    return result
