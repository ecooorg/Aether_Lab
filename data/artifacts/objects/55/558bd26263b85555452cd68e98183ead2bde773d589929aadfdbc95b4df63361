def mod_run_l1(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 3 (Python %); 0 for an empty list."""
    if not values:
        return 0
    max_len = 0
    current_run = 0
    prev_rem = -1
    for x in values:
        current_rem = x % 3
        if current_rem == prev_rem:
            current_run += 1
        else:
            current_run = 1
            prev_rem = current_rem
        if current_run > max_len:
            max_len = current_run
    return max_len
