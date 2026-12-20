def mod_run_l0(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 2 (Python %); 0 for an empty list."""
    if not values:
        return 0
    max_run = 0
    curr_run = 0
    prev_rem = -1
    for x in values:
        rem = x % 2
        if rem == prev_rem:
            curr_run += 1
        else:
            curr_run = 1
            prev_rem = rem
        if curr_run > max_run:
            max_run = curr_run
    return max_run
