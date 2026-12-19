def max_subarray_sum(values):
    """Largest sum of a non-empty contiguous slice; 0 for an empty list."""
    if not values:
        return 0
    current_max = values[0]
    global_max = values[0]
    for x in values[1:]:
        if current_max > 0:
            current_max = current_max + x
        else:
            current_max = x
        if current_max > global_max:
            global_max = current_max
    return global_max
