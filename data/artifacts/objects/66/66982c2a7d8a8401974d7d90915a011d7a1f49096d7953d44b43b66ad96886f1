def distinct_windows_l3(values):
    """Number of runs of 6 consecutive values that are all different; 0 if the list has fewer than 6 values."""
    if len(values) < 6:
        return 0
    count = 0
    i = 0
    limit = len(values) - 5
    while i < limit:
        a, b, c, d, e, f = values[i], values[i+1], values[i+2], values[i+3], values[i+4], values[i+5]
        if a != b and a != c and a != d and a != e and a != f and b != c and b != d and b != e and b != f and c != d and c != e and c != f and d != e and d != f and e != f:
            count = count + 1
        i = i + 1
    return count
