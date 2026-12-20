def lis_gap_l2(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 5; 0 for an empty list."""
    if not values:
        return 0
    dp = []
    for x in values:
        best = 0
        for val, length in dp:
            if x - 5 >= val:
                if length > best:
                    best = length
        new_len = best + 1
        replaced = 0
        new_dp = []
        for val, length in dp:
            if val == x:
                if new_len >= length:
                    new_dp.append((x, new_len))
                else:
                    new_dp.append((val, length))
                replaced = 1
            elif val > x and new_len <= length:
                new_dp.append((val, length))
            else:
                new_dp.append((val, length))
        if not replaced:
            new_dp.append((x, new_len))
        dp = []
        for val, length in new_dp:
            keep = 1
            for v2, l2 in new_dp:
                if v2 <= val and l2 >= length and (v2 < val or l2 > length):
                    keep = 0
            if keep:
                dp.append((val, length))
    return max([l for v, l in dp]) if dp else 0
