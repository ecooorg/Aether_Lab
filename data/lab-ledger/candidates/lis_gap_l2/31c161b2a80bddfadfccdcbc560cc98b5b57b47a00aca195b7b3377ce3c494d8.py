def lis_gap_l2(values):
    """Length of the longest subsequence whose consecutive chosen values each rise by at least 5; 0 for an empty list."""
    if not values:
        return 0
    dp = []
    for x in values:
        best = 0
        for val, length in dp:
            if x - 5 >= val and length > best:
                best = length
        new_len = best + 1
        new_dp = []
        replaced = 0
        for val, length in dp:
            if val == x:
                replaced = 1
                if new_len > length:
                    new_dp.append((val, new_len))
                else:
                    new_dp.append((val, length))
            else:
                new_dp.append((val, length))
        if not replaced:
            new_dp.append((x, new_len))
        
        filtered = []
        for v1, l1 in new_dp:
            dominated = 0
            for v2, l2 in new_dp:
                if v2 <= v1 and l2 >= l1 and (v2 < v1 or l2 > l1):
                    dominated = 1
            if not dominated:
                filtered.append((v1, l1))
        dp = filtered
    
    max_len = 0
    for v, l in dp:
        if l > max_len:
            max_len = l
    return max_len
