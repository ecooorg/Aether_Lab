def mod_run_l1(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 3 (Python %); 0 for an empty list."""
    if not values:
        return 0
    ans = 0
    cur = 0
    last = None
    for x in values:
        rem = x % 3
        if rem == last:
            cur += 1
        else:
            cur = 1
            last = rem
        if cur > ans:
            ans = cur
    return ans
