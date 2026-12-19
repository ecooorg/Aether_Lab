def mod_run_l0(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 2 (Python %); 0 for an empty list."""
    if not values:
        return 0
    ans = 0
    cur = 0
    last = -1
    for x in values:
        rem = x % 2
        if rem == last:
            cur += 1
        else:
            cur = 1
            last = rem
        if cur > ans:
            ans = cur
    return ans
