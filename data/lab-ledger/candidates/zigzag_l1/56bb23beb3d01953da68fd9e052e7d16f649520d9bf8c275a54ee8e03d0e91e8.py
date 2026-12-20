def zigzag_l1(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 2; 0 for an empty list."""
    if not values:
        return 0
    dp_up = [1] * len(values)
    dp_down = [1] * len(values)
    i = 0
    while i < len(values):
        j = 0
        while j < i:
            diff = values[i] - values[j]
            if diff >= 2:
                if dp_down[j] + 1 > dp_up[i]:
                    dp_up[i] = dp_down[j] + 1
            elif diff <= -2:
                if dp_up[j] + 1 > dp_down[i]:
                    dp_down[i] = dp_up[j] + 1
            j += 1
        i += 1
    return max(max(dp_up), max(dp_down))
