def min_coins(values):
    if not values:
        return -1
    target = values[0]
    if target == 0:
        return 0
    if target < 0:
        return -1
    coins = []
    for c in values[1:]:
        if c > 0:
            if c not in coins:
                coins.append(c)
    coins.sort()
    if not coins:
        return -1
    limit = target + 1
    dp = [0] + [limit] * target
    for i in range(1, target + 1):
        for c in coins:
            if c > i:
                break
            prev = dp[i - c] + 1
            if prev < dp[i]:
                dp[i] = prev
    res = dp[target]
    if res < limit:
        return res
    return -1
