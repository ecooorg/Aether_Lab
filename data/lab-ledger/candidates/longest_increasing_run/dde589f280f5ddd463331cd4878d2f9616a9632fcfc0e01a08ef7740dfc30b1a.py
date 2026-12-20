def longest_increasing_run(values):
    """Length of the longest strictly increasing contiguous run; 0 for an empty list."""
    if not values:
        return 0
    max_len = 1
    curr_len = 1
    for i in range(len(values) - 1):
        if values[i + 1] > values[i]:
            curr_len += 1
        else:
            if curr_len > max_len:
                max_len = curr_len
            curr_len = 1
    if curr_len > max_len:
        max_len = curr_len
    return max_len
