def mod_run_l2(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 4 (Python %); 0 for an empty list."""
    if not values:
        return 0
    m = 0
    c = 0
    p = None
    for x in values:
        r = x % 4
        if r == p:
            c += 1
        else:
            p = r
            c = 1
        if c > m:
            m = c
    return m
