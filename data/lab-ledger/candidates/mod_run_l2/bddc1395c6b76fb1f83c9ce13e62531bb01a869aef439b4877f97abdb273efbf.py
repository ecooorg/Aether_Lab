def mod_run_l2(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 4 (Python %); 0 for an empty list."""
    if not values:
        return 0
    ans = 1
    cnt = 1
    prv = values[0] % 4
    for idx in range(1, len(values)):
        cur = values[idx] % 4
        if cur == prv:
            cnt += 1
        else:
            prv = cur
            cnt = 1
        if cnt > ans:
            ans = cnt
    return ans
