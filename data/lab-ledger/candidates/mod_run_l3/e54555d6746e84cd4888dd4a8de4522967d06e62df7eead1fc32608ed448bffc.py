def mod_run_l3(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 7 (Python %); 0 for an empty list."""
    if not values:
        return 0
    ml = 1
    cl = 0
    pr = 8
    for x in values:
        r = x % 7
        if r == pr:
            cl += 1
        else:
            pr = r
            cl = 1
        if cl > ml:
            ml = cl
    return ml
