def mod_run_l1(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 3 (Python %); 0 for an empty list."""
    if not values:
        return 0
    longest = 0
    current = 0
    last_mod = -1
    for x in values:
        m = x % 3
        if m == last_mod:
            current += 1
        else:
            current = 1
            last_mod = m
        if current > longest:
            longest = current
    return longest
