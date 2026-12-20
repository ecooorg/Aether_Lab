def max_subarray_sum(values):
    """Largest sum of a non-empty contiguous slice; 0 for an empty list."""
    if not values:
        return 0
    best = values[0]
    current = 0
    for x in values:
        current = x + (current if current > 0 else 0)
        if current > best:
            best = current
    return best
