def mod_run_l1(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 3 (Python %); 0 for an empty list."""
    mx = 0
    cur = 0
    prev = None
    for v in values:
        rem = v % 3
        if rem == prev:
            cur += 1
        else:
            cur = 1
            prev = rem
        if cur > mx:
            mx = cur
    return mx
