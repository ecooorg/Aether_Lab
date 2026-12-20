def window_max_sum_l0(values):
    """Largest sum of 2 consecutive values; 0 if the list has fewer than 2 values."""
    best = 0
    i = 0
    while i < len(values) - 1:
        curr = values[i] + values[i + 1]
        if i == 0 or curr > best:
            best = curr
        i += 1
    return best
