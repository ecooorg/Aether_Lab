def window_max_sum_l2(values):
    """Largest sum of 5 consecutive values; 0 if the list has fewer than 5 values."""
    if len(values) < 5:
        return 0
    sums = []
    for i in range(len(values) - 4):
        segment_sum = values[i] + values[i + 1] + values[i + 2] + values[i + 3] + values[i + 4]
        sums.append(segment_sum)
    return max(sums)
