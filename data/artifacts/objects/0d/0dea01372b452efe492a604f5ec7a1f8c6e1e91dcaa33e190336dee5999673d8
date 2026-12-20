def mod_run_l2(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 4 (Python %); 0 for an empty list."""
    if not values:
        return 0
    max_count = 0
    current_count = 0
    last_mod = None
    for val in values:
        mod = val % 4
        if mod == last_mod:
            current_count += 1
        else:
            current_count = 1
            last_mod = mod
        if current_count > max_count:
            max_count = current_count
    return max_count
