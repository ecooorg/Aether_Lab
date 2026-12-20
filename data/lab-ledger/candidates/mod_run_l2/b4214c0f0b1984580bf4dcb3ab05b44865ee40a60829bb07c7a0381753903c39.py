def mod_run_l2(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 4 (Python %); 0 for an empty list."""
    if not values:
        return 0
    max_len = 0
    run_len = 0
    curr_rem = None
    for x in values:
        rem = x % 4
        if rem == curr_rem:
            run_len += 1
        else:
            curr_rem = rem
            run_len = 1
        if run_len > max_len:
            max_len = run_len
    return max_len
