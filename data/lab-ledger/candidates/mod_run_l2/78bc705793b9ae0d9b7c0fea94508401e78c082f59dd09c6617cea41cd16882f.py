def mod_run_l2(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 4 (Python %); 0 for an empty list."""
    if not values:
        return 0
    longest = 0
    current = 0
    last_mod = None
    for val in values:
        m = val % 4
        if m == last_mod:
            current += 1
        else:
            last_mod = m
            current = 1
        if current > longest:
            longest = current
    return longest
