def max_subarray_sum(values):
    """Largest sum of a non-empty contiguous slice; 0 for an empty list."""
    if not values:
        return 0
    best = values[0]
    current = 0
    for value in values:
        current += value
        if current > best:
            best = current
        if current < 0:
            current = 0
    return best
