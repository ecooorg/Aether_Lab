def window_max_sum_l2(values):
    """Largest sum of 5 consecutive values; 0 if the list has fewer than 5 values."""
    if len(values) < 5:
        return 0
    current_sum = sum(values[:5])
    max_sum = current_sum
    i = 5
    while i < len(values):
        current_sum += values[i] - values[i - 5]
        if current_sum > max_sum:
            max_sum = current_sum
        i += 1
    return max_sum
