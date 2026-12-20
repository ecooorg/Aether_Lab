def mod_run_l2(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 4 (Python %); 0 for an empty list."""
    if not values:
        return 0
    max_len = 0
    current_len = 0
    current_rem = None
    for val in values:
        rem = val % 4
        if rem == current_rem:
            current_len += 1
        else:
            current_rem = rem
            current_len = 1
        if current_len > max_len:
            max_len = current_len
    return max_len
