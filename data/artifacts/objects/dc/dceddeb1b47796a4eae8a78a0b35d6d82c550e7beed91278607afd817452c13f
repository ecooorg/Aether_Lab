def zigzag_l1(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 2; 0 for an empty list."""
    if not values:
        return 0
    state = [[1, 1] for x in values]
    res = 1
    idx = 0
    for val in values:
        prev_idx = 0
        while prev_idx < idx:
            diff = val - values[prev_idx]
            if diff >= 2:
                if state[prev_idx][1] + 1 > state[idx][0]:
                    state[idx][0] = state[prev_idx][1] + 1
            elif diff <= -2:
                if state[prev_idx][0] + 1 > state[idx][1]:
                    state[idx][1] = state[prev_idx][0] + 1
            prev_idx += 1
        if state[idx][0] > res:
            res = state[idx][0]
        if state[idx][1] > res:
            res = state[idx][1]
        idx += 1
    return res
