def mod_run_l3(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 7 (Python %); 0 for an empty list."""
    if not values:
        return 0
    max_len = 0
    curr_len = 0
    prev_rem = -1
    for i, v in enumerate(values):
        rem = v % 7
        if i == 0 or rem == prev_rem:
            curr_len += 1
        else:
            curr_len = 1
        if curr_len > max_len:
            max_len = curr_len
        prev_rem = rem
    return max_len
