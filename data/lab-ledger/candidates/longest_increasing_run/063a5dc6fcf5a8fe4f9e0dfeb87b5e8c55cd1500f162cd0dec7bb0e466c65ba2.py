def longest_increasing_run(values):
    """Length of the longest strictly increasing contiguous run; 0 for an empty list."""
    if not values:
        return 0
    ans = 1
    c = 1
    for i in range(1, len(values)):
        if values[i] > values[i - 1]:
            c += 1
            if c > ans:
                ans = c
        else:
            c = 1
    return ans
