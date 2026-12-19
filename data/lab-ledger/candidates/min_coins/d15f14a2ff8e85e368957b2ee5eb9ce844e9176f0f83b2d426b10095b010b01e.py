def min_coins(values):
    """values[0] is a target amount, the rest are coin values with unlimited supply (ignore values <= 0): the minimum number of coins summing to the target, 0 for target 0, -1 if impossible or the list is empty."""
    if not values:
        return -1
    t = values[0]
    if t == 0:
        return 0
    if t < 0:
        return -1
    c = []
    for x in values[1:]:
        if x > 0:
            c.append(x)
    if not c:
        return -1
    c = sorted(list(set(c)))
    d = [0] + [-1] * t
    for i in range(1, t + 1):
        m = -1
        for coin in c:
            if coin > i:
                break
            prev = d[i - coin]
            if prev != -1:
                if m == -1 or prev + 1 < m:
                    m = prev + 1
        d[i] = m
    return d[t]
