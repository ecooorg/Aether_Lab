def window_max_sum_l1(values):
    """Largest sum of 3 consecutive values; 0 if the list has fewer than 3 values."""
    if len(values) < 3:
        return 0
    first = values[0] + values[1] + values[2]
    best = first
    current = first
    for i in range(3, len(values)):
        current = current + values[i] - values[i - 3]
        if current > best:
            best = current
    return best
