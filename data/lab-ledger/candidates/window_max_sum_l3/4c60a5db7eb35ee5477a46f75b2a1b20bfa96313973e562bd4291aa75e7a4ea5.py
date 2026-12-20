def window_max_sum_l3(values):
    """Largest sum of 8 consecutive values; 0 if the list has fewer than 8 values."""
    return max([sum(values[i:i+8]) for i in range(len(values) - 7)] or [0])
