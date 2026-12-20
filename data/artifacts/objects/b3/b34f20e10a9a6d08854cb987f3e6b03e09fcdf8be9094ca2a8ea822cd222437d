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
    if not coins:
        return -1
    queue = [0]
    visited = set()
    visited.add(0)
    steps = 0
    while queue:
        steps += 1
        next_queue = []
        for curr in queue:
            for c in coins:
                nxt = curr + c
                if nxt == target:
                    return steps
                if nxt < target and nxt not in visited:
                    visited.add(nxt)
                    next_queue.append(nxt)
        queue = next_queue
    return -1
