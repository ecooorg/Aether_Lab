def window_max_sum_l2(values):
    """Largest sum of 5 consecutive values; 0 if the list has fewer than 5 values."""
    return max([sum(values[i:i+5]) for i in range(len(values) - 4)] or [0])
