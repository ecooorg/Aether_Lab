def window_max_sum_l0(values):
    """Largest sum of 2 consecutive values; 0 if the list has fewer than 2 values."""
    return max([values[i] + values[i + 1] for i in range(len(values) - 1)] or [0])
