def window_max_sum_l0(values):
    """Largest sum of 2 consecutive values; 0 if the list has fewer than 2 values."""
    sums = []
    i = 0
    while i < len(values) - 1:
        sums.append(values[i] + values[i + 1])
        i += 1
    return max(sums) if sums else 0
