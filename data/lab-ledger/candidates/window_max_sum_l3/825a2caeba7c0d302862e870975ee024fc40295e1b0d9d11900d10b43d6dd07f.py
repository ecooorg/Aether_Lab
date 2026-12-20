def window_max_sum_l3(values):
    """Largest sum of 8 consecutive values; 0 if the list has fewer than 8 values."""
    if len(values) < 8:
        return 0
    best_sum = sum(values[0:8])
    current_sum = best_sum
    for i in range(len(values) - 8):
        current_sum = current_sum - values[i] + values[i + 8]
        if current_sum > best_sum:
            best_sum = current_sum
    return int(best_sum)
