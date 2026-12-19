def distinct_windows_l3(values):
    """Number of runs of 6 consecutive values that are all different; 0 if the list has fewer than 6 values."""
    if len(values) < 6:
        return 0
    c = 0
    i = 0
    while i <= len(values) - 6:
        s = values[i : i + 6]
        if len(s) == len(set(s)):
            c += 1
        i += 1
    return c
