def min_coins(values):
    """values[0] is a target amount, the rest are coin values with unlimited supply (ignore values <= 0): the minimum number of coins summing to the target, 0 for target 0, -1 if impossible or the list is empty."""
    if not values:
        return -1
    target = values[0]
    if target == 0:
        return 0
    if target < 0:
        return -1
    coins = sorted(list(set([c for c in values[1:] if c > 0])))
    if not coins:
        return -1
    inf = target + 1
    dp = [0] + [inf] * target
    for i in range(1, target + 1):
        for coin in coins:
            if coin <= i:
                if dp[i - coin] + 1 < dp[i]:
                    dp[i] = dp[i - coin] + 1
            else:
                break
    return dp[target] if dp[target] <= target else -1
