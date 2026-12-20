def zigzag_l3(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 5; 0 for an empty list."""
    if not values:
        return 0
    n = len(values)
    inc = [1] * n
    dec = [1] * n
    for i in range(n):
        for j in range(i):
            diff = values[i] - values[j]
            if diff >= 5:
                if dec[j] + 1 > inc[i]:
                    inc[i] = dec[j] + 1
            if diff <= -5:
                if inc[j] + 1 > dec[i]:
                    dec[i] = inc[j] + 1
    res = 0
    for x in inc:
        if x > res:
            res = x
    for x in dec:
        if x > res:
            res = x
    return res
