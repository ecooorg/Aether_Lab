def mod_run_l0(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 2 (Python %); 0 for an empty list."""
    if not values:
        return 0
    max_len = 1
    curr_len = 1
    i = 1
    while i < len(values):
        if (values[i] % 2) == (values[i - 1] % 2):
            curr_len += 1
        else:
            curr_len = 1
        if curr_len > max_len:
            max_len = curr_len
        i += 1
    return max_len
