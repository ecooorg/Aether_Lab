def max_subarray_sum(values):
    """Largest sum of a non-empty contiguous slice; 0 for an empty list."""
    best = 0
    current = 0
    for value in values:
        current = max(0, current + value)
        best = max(best, current)
    if best == 0 and values:
        best = max(values)
    return best
