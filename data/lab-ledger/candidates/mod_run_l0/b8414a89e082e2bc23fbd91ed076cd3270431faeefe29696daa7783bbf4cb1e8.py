def mod_run_l0(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 2 (Python %); 0 for an empty list."""
    if not values:
        return 0
    m = 0
    c = 0
    p = -1
    for x in values:
        r = x % 2
        if r == p:
            c += 1
        else:
            c = 1
            p = r
        if c > m:
            m = c
    return m
