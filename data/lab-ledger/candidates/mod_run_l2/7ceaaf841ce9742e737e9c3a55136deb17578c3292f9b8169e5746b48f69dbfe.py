def mod_run_l2(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 4 (Python %); 0 for an empty list."""
    res = 0
    cur = 0
    prv = None
    for x in values:
        rem = x % 4
        if rem == prv:
            cur += 1
        else:
            cur = 1
            prv = rem
        if cur > res:
            res = cur
    return res
