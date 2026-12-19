def lis_gap_l2(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 5; 0 for an empty list."""
    if not values:
        return 0
    memo = []
    for val in values:
        idx = 0
        sz = len(memo)
        while idx < sz:
            mid = (idx + sz) // 2
            if memo[mid] <= val - 5:
                idx = mid + 1
            else:
                sz = mid
        if idx == len(memo):
            memo.append(val)
        else:
            if val < memo[idx]:
                memo[idx] = val
    return len(memo)
