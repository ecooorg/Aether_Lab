def zigzag_l3(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 5; 0 for an empty list."""
    if not values:
        return 0
    
    n = len(values)
    up = [1] * n
    down = [1] * n
    
    for i in range(1, n):
        curr_up = 1
        curr_down = 1
        for j in range(i):
            diff = values[i] - values[j]
            if diff >= 5:
                if down[j] + 1 > curr_up:
                    curr_up = down[j] + 1
            elif diff <= -5:
                if up[j] + 1 > curr_down:
                    curr_down = up[j] + 1
        up[i] = curr_up
        down[i] = curr_down
        
    return max(max(up), max(down))
