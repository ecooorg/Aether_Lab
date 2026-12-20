def mod_run_l0(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 2 (Python %); 0 for an empty list."""
    if not values:
        return 0
    max_run = 0
    current_run = 0
    last_mod = None
    for val in values:
        mod = val % 2
        if mod == last_mod:
            current_run += 1
        else:
            current_run = 1
            last_mod = mod
        if current_run > max_run:
            max_run = current_run
    return max_run
