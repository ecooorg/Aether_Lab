def mod_run_l0(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 2 (Python %); 0 for an empty list."""
    if not values:
        return 0
    max_len = 0
    current_len = 0
    last_mod = None
    for val in values:
        current_mod = val % 2
        if current_mod == last_mod:
            current_len += 1
        else:
            current_len = 1
            last_mod = current_mod
        if current_len > max_len:
            max_len = current_len
    return max_len
