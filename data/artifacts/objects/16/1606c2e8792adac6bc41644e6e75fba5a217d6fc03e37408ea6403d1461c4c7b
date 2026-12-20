def longest_increasing_run(values):
    """Length of the longest strictly increasing contiguous run; 0 for an empty list."""
    if not values:
        return 0
    max_len = 1
    curr_len = 1
    idx = 1
    while idx < len(values):
        if values[idx] > values[idx - 1]:
            curr_len += 1
        else:
            if curr_len > max_len:
                max_len = curr_len
            curr_len = 1
        idx += 1
    if curr_len > max_len:
        max_len = curr_len
    return max_len
