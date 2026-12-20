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
    seen = set()
    for v in values[1:]:
        if v > 0 and v not in seen:
            coins.append(v)
            seen.add(v)
    if not coins:
        return -1
    dp = [0] + [target + 1] * target
    for i in range(1, target + 1):
        for c in coins:
            if c <= i:
                if dp[i - c] + 1 < dp[i]:
                    dp[i] = dp[i - c] + 1
    return dp[target] if dp[target] <= target else -1
