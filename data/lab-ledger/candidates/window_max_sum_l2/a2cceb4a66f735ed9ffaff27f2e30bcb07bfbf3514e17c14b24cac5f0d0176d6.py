def window_max_sum_l2(values):
    """Largest sum of 5 consecutive values; 0 if the list has fewer than 5 values."""
    if len(values) < 5:
        return 0
    current_sum = sum(values[:5])
    max_sum = current_sum
    for i in range(5, len(values)):
        current_sum = current_sum - values[i - 5] + values[i]
        if current_sum > max_sum:
            max_sum = current_sum
    return max_sum
