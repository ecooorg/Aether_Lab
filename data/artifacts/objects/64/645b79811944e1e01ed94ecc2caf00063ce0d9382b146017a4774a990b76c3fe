def mod_run_l1(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 3 (Python %); 0 for an empty list."""
    if not values:
        return 0
    max_len = 0
    curr_len = 0
    prev_rem = -1
    for v in values:
        rem = v % 3
        if rem == prev_rem:
            curr_len += 1
        else:
            if curr_len > max_len:
                max_len = curr_len
            curr_len = 1
            prev_rem = rem
    if curr_len > max_len:
        max_len = curr_len
    return max_len
