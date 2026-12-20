def min_coins(values):
    """values[0] is a target amount, the rest are coin values with unlimited supply (ignore values <= 0): the minimum number of coins summing to the target, 0 for target 0, -1 if impossible or the list is empty."""
    if not values:
        return -1
    target = values[0]
    if target == 0:
        return 0
    if target < 0:
        return -1
    coins = [c for c in values[1:] if c > 0]
    if not coins:
        return -1
    dp = [0] + [-1] * target
    queue = [0]
    while queue:
        curr = queue.pop(0)
        curr_coins = dp[curr]
        if curr == target:
            return curr_coins
        for c in coins:
            nxt = curr + c
            if nxt <= target:
                if dp[nxt] == -1 or curr_coins + 1 < dp[nxt]:
                    dp[nxt] = curr_coins + 1
                    queue.append(nxt)
    return dp[target]
