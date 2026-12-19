def window_max_sum_l0(values):
    """Largest sum of 2 consecutive values; 0 if the list has fewer than 2 values."""
    if len(values) < 2:
        return 0
    total = values[0] + values[1]
    best = total
    for i in range(2, len(values)):
        total = total - values[i - 2] + values[i]
        if total > best:
            best = total
    return best
