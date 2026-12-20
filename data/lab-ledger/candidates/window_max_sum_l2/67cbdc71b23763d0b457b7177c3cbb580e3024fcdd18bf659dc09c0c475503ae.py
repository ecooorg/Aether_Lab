def window_max_sum_l2(values):
    """Largest sum of 5 consecutive values; 0 if the list has fewer than 5 values."""
    if len(values) < 5:
        return 0
    it = (sum(values[i:i + 5]) for i in range(len(values) - 4))
    best = values[0] + values[1] + values[2] + values[3] + values[4]
    for val in it:
        if val > best:
            best = val
    return best
