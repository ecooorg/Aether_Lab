def repeated_in_order(values):
    seen = set()
    done = set()
    result = []
    for value in values:
        if value not in seen:
            if value not in done:
                done.add(value)
            else:
                seen.add(value)
                result.append(value)
        else:
            done.add(value)
    return result
