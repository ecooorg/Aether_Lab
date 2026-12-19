def mod_run_l1(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 3 (Python %); 0 for an empty list."""
    if not values:
        return 0
    max_len = 0
    curr_len = 0
    last_rem = None
    for val in values:
        rem = val % 3
        if rem == last_rem:
            curr_len += 1
        else:
            if curr_len > max_len:
                max_len = curr_len
            curr_len = 1
            last_rem = rem
    return max(max_len, curr_len)
