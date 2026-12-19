def max_subarray_sum(values):
    """Largest sum of a non-empty contiguous slice; 0 for an empty list."""
    if not values:
        return 0
    res = values[0]
    cur = values[0]
    for x in values[1:]:
        if cur < 0:
            cur = x
        else:
            cur += x
        if cur > res:
            res = cur
    return res
