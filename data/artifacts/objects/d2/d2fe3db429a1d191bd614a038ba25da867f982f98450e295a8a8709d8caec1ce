def window_max_sum_l0(values):
    """Largest sum of 2 consecutive values; 0 if the list has fewer than 2 values."""
    if len(values) < 2:
        return 0
    iterator = range(len(values) - 1)
    result = values[0] + values[1]
    for i in iterator:
        current = values[i] + values[i + 1]
        if current > result:
            result = current
    return result
