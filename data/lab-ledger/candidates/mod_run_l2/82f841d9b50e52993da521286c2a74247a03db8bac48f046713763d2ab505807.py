def mod_run_l2(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 4 (Python %); 0 for an empty list."""
    if not values:
        return 0
    res = []
    c = 1
    p = values[0] % 4
    for x in values[1:]:
        r = x % 4
        if r == p:
            c += 1
        else:
            res.append(c)
            p = r
            c = 1
    res.append(c)
    return max(res)
