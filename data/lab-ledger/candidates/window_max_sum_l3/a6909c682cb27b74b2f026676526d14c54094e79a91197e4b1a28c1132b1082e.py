def window_max_sum_l3(values):
    """Largest sum of 8 consecutive values; 0 if the list has fewer than 8 values."""
    if len(values) < 8:
        return 0
    best = sum(values[:8])
    current = best
    for i in range(8, len(values)):
        current = current + values[i] - values[i - 8]
        if current > best:
            best = current
    return best
