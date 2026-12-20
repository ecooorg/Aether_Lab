def zigzag_l1(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 2; 0 for an empty list."""
    if not values:
        return 0
    dp_up = [1] * len(values)
    dp_down = [1] * len(values)
    max_len = 1
    for i, v in enumerate(values):
        for j in range(i):
            diff = v - values[j]
            if diff >= 2 and dp_down[j] + 1 > dp_up[i]:
                dp_up[i] = dp_down[j] + 1
            elif diff <= -2 and dp_up[j] + 1 > dp_down[i]:
                dp_down[i] = dp_up[j] + 1
        if dp_up[i] > max_len:
            max_len = dp_up[i]
        if dp_down[i] > max_len:
            max_len = dp_down[i]
    return max_len
