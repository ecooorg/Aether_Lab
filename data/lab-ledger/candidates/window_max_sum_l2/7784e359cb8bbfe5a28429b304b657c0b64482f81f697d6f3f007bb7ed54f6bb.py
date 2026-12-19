def window_max_sum_l2(values):
    """Largest sum of 5 consecutive values; 0 if the list has fewer than 5 values."""
    if len(values) < 5:
        return 0
    total = sum(values[:5])
    best = total
    for idx in range(5, len(values)):
        total += values[idx] - values[idx - 5]
        if total > best:
            best = total
    return best
