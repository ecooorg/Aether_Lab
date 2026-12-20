def mod_run_l2(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 4 (Python %); 0 for an empty list."""
    if not values:
        return 0
    res = 0
    cur = 0
    mod = None
    for x in values:
        m = x % 4
        if m == mod:
            cur += 1
        else:
            mod = m
            cur = 1
        if cur > res:
            res = cur
    return res
