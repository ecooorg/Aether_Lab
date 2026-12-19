def mod_run_l1(values):
    """Length of the longest contiguous run whose values have the same remainder modulo 3 (Python %); 0 for an empty list."""
    if not values:
        return 0
    rems = [x % 3 for x in values]
    res = 1
    c = 1
    for i in range(1, len(rems)):
        c = c + 1 if rems[i] == rems[i - 1] else 1
        if c > res:
            res = c
    return res
