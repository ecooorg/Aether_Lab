def mod_run_l0(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 2 (Python %); 0 for an empty list."""
    if not values:
        return 0
    max_len = 0
    curr_len = 0
    last_mod = -1
    for x in values:
        current_mod = x % 2
        if current_mod == last_mod:
            curr_len += 1
        else:
            curr_len = 1
            last_mod = current_mod
        if curr_len > max_len:
            max_len = curr_len
    return max_len
