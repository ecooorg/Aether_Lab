def window_max_sum_l3(values):
    """Largest sum of 8 consecutive values; 0 if the list has fewer than 8 values."""
    if len(values) < 8:
        return 0
    candidate = sum(values[:8])
    peak = candidate
    for idx in range(8, len(values)):
        candidate = candidate + values[idx] - values[idx - 8]
        if candidate > peak:
            peak = candidate
    return peak
