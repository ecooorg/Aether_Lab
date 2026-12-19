def window_max_sum_l1(values):
    """Largest sum of 3 consecutive values; 0 if the list has fewer than 3 values."""
    if len(values) < 3:
        return 0
    sums = []
    i = 0
    while i <= len(values) - 3:
        sums.append(values[i] + values[i + 1] + values[i + 2])
        i = i + 1
    return max(sums)
