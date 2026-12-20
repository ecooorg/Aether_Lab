def zigzag_l0(values):
    """Length of the longest subsequence whose consecutive chosen values alternate between rising and falling, each step changing by at least 1; 0 for an empty list."""
    if not values:
        return 0
    state = [1, 1]
    for current_index in range(1, len(values)):
        difference = values[current_index] - values[current_index - 1]
        if difference > 0:
            state[0] = state[1] + 1
        elif difference < 0:
            state[1] = state[0] + 1
    return max(state)
