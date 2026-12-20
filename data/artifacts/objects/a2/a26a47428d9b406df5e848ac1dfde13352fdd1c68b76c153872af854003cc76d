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
    for x in values[1:]:
        if x > 0:
            coins.add(x)
    valid_coins = sorted(list(coins))
    if not valid_coins:
        return -1
    dp = [0] + [-1] * target
    for i in range(target + 1):
        if dp[i] == -1:
            continue
        current_coins = dp[i]
        if i == target:
            return current_coins
        for c in valid_coins:
            nxt = i + c
            if nxt <= target:
                if dp[nxt] == -1 or current_coins + 1 < dp[nxt]:
                    dp[nxt] = current_coins + 1
    return dp[target]
