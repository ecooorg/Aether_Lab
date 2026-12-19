def mod_run_l2(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 4 (Python %); 0 for an empty list."""
    if not values:
        return 0
    best = 0
    current = 0
    prev = None
    for x in values:
        r = x % 4
        if r == prev:
            current += 1
        else:
            prev = r
            current = 1
        if current > best:
            best = current
    return best
