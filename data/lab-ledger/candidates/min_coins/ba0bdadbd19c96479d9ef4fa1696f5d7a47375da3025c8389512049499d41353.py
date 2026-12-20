def min_coins(values):
    """values[0] is a target amount, the rest are coin values with unlimited supply (ignore values <= 0): the minimum number of coins summing to the target, 0 for target 0, -1 if impossible or the list is empty."""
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
    dp = [0] + [-1] * target
    for i in range(1, target + 1):
        m = -1
        for c in coins:
            if c > i:
                break
            if dp[i - c] != -1:
                if m == -1 or dp[i - c] + 1 < m:
                    m = dp[i - c] + 1
        dp[i] = m
    return dp[target]
