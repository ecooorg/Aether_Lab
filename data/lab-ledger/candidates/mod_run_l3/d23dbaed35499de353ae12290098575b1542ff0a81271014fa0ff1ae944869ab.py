def mod_run_l3(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 7 (Python %); 0 for an empty list."""
    if not values:
        return 0
    max_len = 0
    curr_len = 0
    last_rem = 7
    for x in values:
        rem = x % 7
        if rem == last_rem:
            curr_len += 1
        else:
            curr_len = 1
            last_rem = rem
        if curr_len > max_len:
            max_len = curr_len
    return max_len
