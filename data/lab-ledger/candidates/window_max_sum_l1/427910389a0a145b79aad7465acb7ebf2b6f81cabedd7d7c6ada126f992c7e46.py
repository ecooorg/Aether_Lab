def window_max_sum_l1(values):
    """Largest sum of 3 consecutive values; 0 if the list has fewer than 3 values."""
    if len(values) < 3:
        return 0
    current = values[0] + values[1] + values[2]
    best = current
    i = 3
    while i < len(values):
        current += values[i] - values[i - 3]
        if current > best:
            best = current
        i += 1
    return best
