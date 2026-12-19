def window_max_sum_l3(values):
    """Largest sum of 8 consecutive values; 0 if the list has fewer than 8 values."""
    if len(values) < 8:
        return 0
    total = sum(values[:8])
    best = total
    for index in range(8, len(values)):
        total += values[index] - values[index - 8]
        if total > best:
            best = total
    return best
