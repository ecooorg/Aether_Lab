def mod_run_l2(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 4 (Python %); 0 for an empty list."""
    if not values:
        return 0
    max_len = 1
    curr_len = 1
    prev_rem = values[0] % 4
    for i in range(1, len(values)):
        rem = values[i] % 4
        if rem == prev_rem:
            curr_len += 1
        else:
            prev_rem = rem
            curr_len = 1
        if curr_len > max_len:
            max_len = curr_len
    return max_len
