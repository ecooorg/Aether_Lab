def mod_run_l3(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 7 (Python %); 0 for an empty list."""
    if not values:
        return 0
    ans = 0
    cur = 0
    rem = 8
    for x in values:
        r = x % 7
        if r == rem:
            cur += 1
        else:
            rem = r
            cur = 1
        if cur > ans:
            ans = cur
    return ans
