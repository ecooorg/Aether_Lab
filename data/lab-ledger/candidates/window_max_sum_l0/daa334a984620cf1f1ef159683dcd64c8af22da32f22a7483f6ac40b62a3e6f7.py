def window_max_sum_l0(values):
    """Largest sum of 2 consecutive values; 0 if the list has fewer than 2 values."""
    if len(values) < 2:
        return 0
    best = values[0] + values[1]
    for i in range(1, len(values) - 1):
        current = values[i] + values[i + 1]
        if current > best:
            best = current
    return best
