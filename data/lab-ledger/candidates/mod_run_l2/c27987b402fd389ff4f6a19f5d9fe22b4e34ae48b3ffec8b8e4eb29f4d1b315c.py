def mod_run_l2(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 4 (Python %); 0 for an empty list."""
    if not values:
        return 0
    m = 1
    c = 1
    p = values[0] % 4
    for v in values[1:]:
        r = v % 4
        c = c + 1 if r == p else 1
        p = r
        if c > m:
            m = c
    return m
