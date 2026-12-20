def window_max_sum_l1(values):
    """Largest sum of 3 consecutive values; 0 if the list has fewer than 3 values."""
    if len(values) < 3:
        return 0
    current_sum = values[0] + values[1] + values[2]
    max_sum = current_sum
    for i in range(3, len(values)):
        current_sum = current_sum - values[i - 3] + values[i]
        if current_sum > max_sum:
            max_sum = current_sum
    return max_sum
