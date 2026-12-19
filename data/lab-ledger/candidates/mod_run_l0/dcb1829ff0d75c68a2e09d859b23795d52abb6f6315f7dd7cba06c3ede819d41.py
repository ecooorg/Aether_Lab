def mod_run_l0(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 2 (Python %); 0 for an empty list."""
    if not values:
        return 0
    ans = 1
    cur = 1
    for i in range(len(values) - 1):
        if (values[i] % 2) == (values[i + 1] % 2):
            cur += 1
        else:
            if cur > ans:
                ans = cur
            cur = 1
    if cur > ans:
        ans = cur
    return ans
