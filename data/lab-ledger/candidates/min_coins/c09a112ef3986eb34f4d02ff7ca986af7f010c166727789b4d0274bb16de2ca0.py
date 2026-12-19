def min_coins(values):
    if not values:
        return -1
    target = values[0]
    if target == 0:
        return 0
    if target < 0:
        return -1
    coins = set()
    for x in values[1:]:
        if x > 0 and x <= target:
            coins.add(x)
    if not coins:
        return -1
    coins = sorted(list(coins))
    dp = [0] + [-1] * target
    for i in range(target + 1):
        curr = dp[i]
        if curr == -1:
            continue
        for c in coins:
            nxt = i + c
            if nxt > target:
                break
            if dp[nxt] == -1 or curr + 1 < dp[nxt]:
                dp[nxt] = curr + 1
    return dp[target]
