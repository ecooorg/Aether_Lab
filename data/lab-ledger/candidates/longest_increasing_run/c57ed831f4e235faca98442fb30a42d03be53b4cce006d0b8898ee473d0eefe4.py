def longest_increasing_run(values):
    """Length of the longest strictly increasing contiguous run; 0 for an empty list."""
    if not values:
        return 0
    max_len = 1
    curr_len = 1
    for i in range(1, len(values)):
        if values[i] > values[i - 1]:
            curr_len += 1
            if curr_len > max_len:
                max_len = curr_len
        else:
            curr_len = 1
    return max_len
