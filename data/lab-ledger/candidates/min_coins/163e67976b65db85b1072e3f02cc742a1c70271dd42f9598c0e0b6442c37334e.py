def min_coins(values):
    if len(values) == 0:
        return -1
    target = values[0]
    if target == 0:
        return 0
    if target < 0:
        return -1
    items = [v for v in values[1:] if v > 0]
    big = target + 1
    best = [0] + [big] * target
    for amount in range(1, target + 1):
        for item in items:
            if item <= amount and best[amount - item] + 1 < best[amount]:
                best[amount] = best[amount - item] + 1
    if best[target] < big:
        return best[target]
    return -1
