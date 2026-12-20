def window_max_sum_l2(values):
    """Largest sum of 5 consecutive values; 0 if the list has fewer than 5 values."""
    if len(values) < 5:
        return 0
    s = sum(values[:5])
    m = s
    for i in range(len(values) - 5):
        s += values[i + 5] - values[i]
        if s > m:
            m = s
    return m
