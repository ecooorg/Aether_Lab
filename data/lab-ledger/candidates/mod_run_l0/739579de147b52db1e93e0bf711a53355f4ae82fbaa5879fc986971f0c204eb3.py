def mod_run_l0(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 2 (Python %); 0 for an empty list."""
    if not values:
        return 0
    res = 1
    cur = 1
    p = values[0] % 2
    for x in values[1:]:
        n = x % 2
        if n == p:
            cur += 1
        else:
            if cur > res:
                res = cur
            cur = 1
            p = n
    if cur > res:
        res = cur
    return res
