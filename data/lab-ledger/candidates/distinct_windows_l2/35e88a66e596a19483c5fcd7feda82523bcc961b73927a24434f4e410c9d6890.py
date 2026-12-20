def distinct_windows_l2(values):
    """Number of runs of 4 consecutive values that are all different; 0 if the list has fewer than 4 values."""
    c = 0
    l = len(values)
    for i in range(l - 3):
        a = values[i]
        b = values[i+1]
        if a == b:
            continue
        d = values[i+2]
        if a == d or b == d:
            continue
        e = values[i+3]
        if a == e or b == e or d == e:
            continue
        c += 1
    return c
