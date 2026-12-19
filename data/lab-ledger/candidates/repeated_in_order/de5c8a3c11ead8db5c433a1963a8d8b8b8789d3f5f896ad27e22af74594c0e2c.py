def repeated_in_order(values):
    done = set()
    seen = set()
    result = []
    for value in values:
        if value not in seen:
            if value not in done:
                done.add(value)
            else:
                seen.add(value)
                result.append(value)
    return result
