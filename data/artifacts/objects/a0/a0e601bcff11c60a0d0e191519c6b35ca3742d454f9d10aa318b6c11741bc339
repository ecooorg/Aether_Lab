def distinct_windows_l3(values):
    """Number of runs of 6 consecutive values that are all different; 0 if the list has fewer than 6 values."""
    if len(values) < 6:
        return 0
    c = 0
    i = 0
    w = len(values) - 5
    while i < w:
        if len(set(values[i:i+6])) == 6:
            c += 1
        i += 1
    return c
