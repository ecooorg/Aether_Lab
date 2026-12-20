def window_max_sum_l3(values):
    """Largest sum of 8 consecutive values; 0 if the list has fewer than 8 values."""
    if len(values) < 8:
        return 0
    sums = [sum(values[i:i + 8]) for i in range(len(values) - 7)]
    result = sums[0]
    for s in sums:
        if s > result:
            result = s
    return result
