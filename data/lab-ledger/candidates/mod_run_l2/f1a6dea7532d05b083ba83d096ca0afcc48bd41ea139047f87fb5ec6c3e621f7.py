def mod_run_l2(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 4 (Python %); 0 for an empty list."""
    if not values:
        return 0
    ans = 0
    cnt = 0
    bound = None
    for item in values:
        mod = item % 4
        if mod == bound:
            cnt += 1
        else:
            bound = mod
            cnt = 1
        if cnt > ans:
            ans = cnt
    return ans
