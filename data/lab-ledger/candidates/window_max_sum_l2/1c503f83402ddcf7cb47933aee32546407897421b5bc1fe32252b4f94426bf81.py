def window_max_sum_l2(values):
    """Largest sum of 5 consecutive values; 0 if the list has fewer than 5 values."""
    if len(values) < 5:
        return 0
    current_sum = sum(values[:5])
    best = current_sum
    idx = 5
    while idx < len(values):
        current_sum = current_sum - values[idx - 5] + values[idx]
        if current_sum > best:
            best = current_sum
        idx += 1
    return best
