def longest_increasing_run(values):
    """Length of the longest strictly increasing contiguous run; 0 for an empty list."""
    if not values:
        return 0
    runs = []
    curr = 1
    for i, v in enumerate(values[1:], 1):
        if v > values[i - 1]:
            curr += 1
        else:
            runs.append(curr)
            curr = 1
    runs.append(curr)
    return max(runs) if runs else 0
