def min_coins(values):
    if not values:
        return -1
    t = values[0]
    if t == 0:
        return 0
    if t < 0:
        return -1
    c = []
    for v in values[1:]:
        if v > 0:
            if v not in c:
                c.append(v)
    b = t + 1
    dp = [0] + [b] * t
    for i in range(1, t + 1):
        for x in c:
            if x <= i:
                p = dp[i - x] + 1
                if p < dp[i]:
                    dp[i] = p
    ans = dp[t]
    if ans < b:
        return ans
    return -1
