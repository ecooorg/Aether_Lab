def repeated_in_order(values):
    done = set()
    result = []
    for value in values:
        if value not in done:
            done.add(value)
        else:
            if value not in result:
                result.append(value)
    return result
