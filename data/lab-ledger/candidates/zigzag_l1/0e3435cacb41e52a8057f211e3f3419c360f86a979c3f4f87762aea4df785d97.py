def zigzag_l1(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 2; 0 for an empty list."""
    if not values:
        return 0
    max_len = 0
    stack = []
    for x in values:
        stack.append((x, 0))
    i = 0
    while i < len(values):
        val = values[i]
        curr_up = 1
        curr_down = 1
        j = 0
        while j < i:
            prev_val, prev_up, prev_down = stack[j]
            diff = val - prev_val
            if diff >= 2:
                if prev_down + 1 > curr_up:
                    curr_up = prev_down + 1
            elif diff <= -2:
                if prev_up + 1 > curr_down:
                    curr_down = prev_up + 1
            j += 1
        stack[i] = (val, curr_up, curr_down)
        if curr_up > max_len:
            max_len = curr_up
        if curr_down > max_len:
            max_len = curr_down
        i += 1
    return max_len
