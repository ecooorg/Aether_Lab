def window_max_sum_l2(values):
    """Largest sum of 5 consecutive values; 0 if the list has fewer than 5 values."""
    if len(values) < 5:
        return 0
    sums = []
    i = 0
    while i <= len(values) - 5:
        sums.append(sum(values[i:i + 5]))
        i += 1
    return max(sums)
