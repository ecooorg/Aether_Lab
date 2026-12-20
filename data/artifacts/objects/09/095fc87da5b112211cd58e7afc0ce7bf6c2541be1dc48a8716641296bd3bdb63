def zigzag_l1(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 2; 0 for an empty list."""
    if not values:
        return 0
    seq = []
    for x in values:
        seq.extend([x])
    memo = []
    idx = 0
    while idx < len(seq):
        memo.append([1, 1])
        idx += 1
    best = 1
    i = 0
    while i < len(seq):
        j = 0
        while j < i:
            d = seq[i] - seq[j]
            if d >= 2:
                if memo[j][1] + 1 > memo[i][0]:
                    memo[i][0] = memo[j][1] + 1
            if d <= -2:
                if memo[j][0] + 1 > memo[i][1]:
                    memo[i][1] = memo[j][0] + 1
            j += 1
        if memo[i][0] > best:
            best = memo[i][0]
        if memo[i][1] > best:
            best = memo[i][1]
        i += 1
    return best
