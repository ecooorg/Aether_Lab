def mod_run_l0(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 2 (Python %); 0 for an empty list."""
    if not values:
        return 0
    ans = cur = 1
    prev = values[0] % 2
    for x in values[1:]:
        rem = x % 2
        if rem == prev:
            cur += 1
        else:
            cur = 1
            prev = rem
        if cur > ans:
            ans = cur
    return ans
