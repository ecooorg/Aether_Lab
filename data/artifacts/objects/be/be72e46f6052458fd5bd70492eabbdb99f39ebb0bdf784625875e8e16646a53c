def distinct_windows_l3(values):
    """Number of runs of 6 consecutive values that are all different; 0 if the list has fewer than 6 values."""
    c = 0
    i = 0
    n = len(values) - 5
    while i < n:
        if len(set(values[i:i + 6])) == 6:
            c = c + 1
        i = i + 1
    return c
