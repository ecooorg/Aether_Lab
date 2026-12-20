def window_max_sum_l0(values):
    """Largest sum of 2 consecutive values; 0 if the list has fewer than 2 values."""
    if len(values) < 2:
        return 0
    best = values[0] + values[1]
    for i in range(len(values) - 1):
        current_sum = values[i] + values[i + 1]
        if current_sum > best:
            best = current_sum
    return best
