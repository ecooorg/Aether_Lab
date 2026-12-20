def zigzag_l3(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 5; 0 for an empty list."""
    if not values:
        return 0
    n = len(values)
    inc = [1] * n
    dec = [1] * n
    for i in range(n):
        for j in range(i):
            if values[i] - values[j] >= 5:
                if dec[j] + 1 > inc[i]:
                    inc[i] = dec[j] + 1
            elif values[j] - values[i] >= 5:
                if inc[j] + 1 > dec[i]:
                    dec[i] = inc[j] + 1
    res = 0
    for i in range(n):
        if inc[i] > res:
            res = inc[i]
        if dec[i] > res:
            res = dec[i]
    return res
