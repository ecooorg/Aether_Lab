def window_max_sum_l0(values):
    """Largest sum of 2 consecutive values; 0 if the list has fewer than 2 values."""
    if len(values) < 2:
        return 0
    pairs = [values[i] + values[i + 1] for i in range(len(values) - 1)]
    best = pairs[0]
    for p in pairs:
        if p > best:
            best = p
    return best
