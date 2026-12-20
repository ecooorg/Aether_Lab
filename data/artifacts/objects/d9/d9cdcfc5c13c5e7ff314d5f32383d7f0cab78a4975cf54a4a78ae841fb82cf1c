def zigzag_l2(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 3; 0 for an empty list."""
    if not values:
        return 0
    up = 1
    down = 1
    for x in values:
        u_next = 1
        d_next = 1
        # We can maintain the best lengths ending with current value x 
        # by checking all previous possible transitions. Since we don't have 
        # a history kept in a list easily without memory, let's store states 
        # or use a compact approach. Wait, standard DP needs past elements.
        # Let's use two lists of size n, but optimized with generator or list comprehensions 
        # to fit a new niche (e.g. list comprehension / functional style).
        pass
    
    n = len(values)
    u = [1] * n
    d = [1] * n
    for i in range(n):
        vi = values[i]
        u[i] = max([1] + [d[j] + 1 for j in range(i) if vi - values[j] >= 3])
        d[i] = max([1] + [u[j] + 1 for j in range(i) if values[j] - vi >= 3])
    return max(u + d) if values else 0
