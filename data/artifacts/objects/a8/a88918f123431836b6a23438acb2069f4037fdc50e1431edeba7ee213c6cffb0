def distinct_windows_l2(values):
    """Number of runs of 4 consecutive values that are all different; 0 if the list has fewer than 4 values."""
    s = 0
    for i in range(len(values) - 3):
        if len(set([values[i], values[i+1], values[i+2], values[i+3]])) == 4:
            s += 1
    return s
