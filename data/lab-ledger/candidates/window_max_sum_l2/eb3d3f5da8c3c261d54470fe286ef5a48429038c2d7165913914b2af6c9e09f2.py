def window_max_sum_l2(values):
    """Largest sum of 5 consecutive values; 0 if the list has fewer than 5 values."""
    if len(values) < 5:
        return 0
    sums = [sum(values[i:i + 5]) for i in range(len(values) - 4)]
    best = sums[0]
    for val in sums:
        if val > best:
            best = val
    return best
