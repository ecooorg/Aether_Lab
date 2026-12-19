def repeated_in_order(values):
    done = set()
    seen = []
    for value in values:
        if value not in done:
            done.add(value)
        else:
            if value not in seen:
                seen.append(value)
    return seen
