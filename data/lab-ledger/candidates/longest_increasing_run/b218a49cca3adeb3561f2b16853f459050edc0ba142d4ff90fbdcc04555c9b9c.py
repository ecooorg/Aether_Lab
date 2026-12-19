def longest_increasing_run(values):
    """Length of the longest strictly increasing contiguous run; 0 for an empty list."""
    if not values:
        return 0
    best = 1
    current = 1
    index = 1
    while index < len(values):
        if values[index] > values[index - 1]:
            current += 1
        else:
            if current > best:
                best = current
            current = 1
        index += 1
    if current > best:
        best = current
    return best
