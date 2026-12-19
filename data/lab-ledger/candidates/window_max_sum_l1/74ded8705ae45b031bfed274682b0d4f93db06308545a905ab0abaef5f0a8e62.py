def window_max_sum_l1(values):
    """Largest sum of 3 consecutive values; 0 if the list has fewer than 3 values."""
    if len(values) < 3:
        return 0
    i = 0
    best = values[0] + values[1] + values[2]
    while i <= len(values) - 3:
        current = values[i] + values[i + 1] + values[i + 2]
        if current > best:
            best = current
        i = i + 1
    return best
