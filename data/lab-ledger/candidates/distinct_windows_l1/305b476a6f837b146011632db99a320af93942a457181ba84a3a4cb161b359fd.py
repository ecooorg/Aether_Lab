def distinct_windows_l1(values):
    """Number of runs of 3 consecutive values that are all different; 0 if the list has fewer than 3 values."""
    if len(values) < 3:
        return 0
    c = 0
    for i in range(len(values) - 2):
        if values[i] != values[i+1] and values[i+1] != values[i+2] and values[i] != values[i+2]:
            c += 1
    return c
