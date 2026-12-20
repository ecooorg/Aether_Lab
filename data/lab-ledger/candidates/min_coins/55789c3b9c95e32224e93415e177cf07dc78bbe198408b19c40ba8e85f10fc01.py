def min_coins(values):
    """values[0] is a target amount, the rest are coin values with unlimited supply (ignore values <= 0): the minimum number of coins summing to the target, 0 for target 0, -1 if impossible or the list is empty."""
    if not values:
        return -1
    target = values[0]
    if target == 0:
        return 0
    if target < 0:
        return -1
    coins = set()
    for c in values[1:]:
        if c > 0 and c <= target:
            coins.add(c)
    coins = sorted(list(coins))
    if not coins:
        return -1
    limit = target + 1
    dp = [0] + [limit] * target
    for i in range(1, target + 1):
        m = limit
        for c in coins:
            if c > i:
                break
            v = dp[i - c]
            if v + 1 < m:
                m = v + 1
        dp[i] = m
    res = dp[target]
    if res < limit:
        return res
    return -1
