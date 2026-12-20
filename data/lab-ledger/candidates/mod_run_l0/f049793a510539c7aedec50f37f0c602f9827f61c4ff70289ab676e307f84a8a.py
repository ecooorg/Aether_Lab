def mod_run_l0(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 2 (Python %); 0 for an empty list."""
    if not values:
        return 0
    max_len = 0
    curr_len = 0
    last_mod = None
    for x in values:
        mod = x % 2
        if mod == last_mod:
            curr_len += 1
        else:
            curr_len = 1
            last_mod = mod
        if curr_len > max_len:
            max_len = curr_len
    return max_len
