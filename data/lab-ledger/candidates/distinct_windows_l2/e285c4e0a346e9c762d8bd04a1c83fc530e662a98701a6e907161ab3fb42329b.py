def distinct_windows_l2(values):
    """Number of runs of 4 consecutive values that are all different; 0 if the list has fewer than 4 values."""
    c = 0
    i = 0
    n = len(values) - 3
    while i < n:
        a = values[i]
        b = values[i+1]
        d = values[i+2]
        e = values[i+3]
        if a != b and a != d and a != e and b != d and b != e and d != e:
            c += 1
        i += 1
    return c
