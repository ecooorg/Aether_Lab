def mod_run_l2(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 4 (Python %); 0 for an empty list."""
    if not values:
        return 0
    best = 0
    current = 0
    prev = None
    for v in values:
        m = v % 4
        if m == prev:
            current += 1
        else:
            prev = m
            current = 1
        if current > best:
            best = current
    return best
