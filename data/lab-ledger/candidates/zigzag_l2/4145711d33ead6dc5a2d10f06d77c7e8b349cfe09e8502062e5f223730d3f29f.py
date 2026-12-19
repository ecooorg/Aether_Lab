def zigzag_l2(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 3; 0 for an empty list."""
    if not values:
        return 0
    n = len(values)
    u = [1] * n
    d = [1] * n
    for i in range(n):
        vi = values[i]
        u[i] = max([1] + [d[j] + 1 for j in range(i) if vi - values[j] >= 3])
        d[i] = max([1] + [u[j] + 1 for j in range(i) if values[j] - vi >= 3])
    return max(u + d)
