def distinct_windows_l2(values):
    """Number of runs of 4 consecutive values that are all different; 0 if the list has fewer than 4 values."""
    c = 0
    for i in range(len(values) - 3):
        w = values[i : i + 4]
        if w[0] != w[1] and w[0] != w[2] and w[0] != w[3] and w[1] != w[2] and w[1] != w[3] and w[2] != w[3]:
            c += 1
    return c
