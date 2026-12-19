def window_max_sum_l3(values):
    """Largest sum of 8 consecutive values; 0 if the list has fewer than 8 values."""
    if len(values) < 8:
        return 0
    current_sum = sum(values[:8])
    max_sum = current_sum
    for i in range(8, len(values)):
        current_sum = current_sum - values[i - 8] + values[i]
        if current_sum > max_sum:
            max_sum = current_sum
    return max_sum
