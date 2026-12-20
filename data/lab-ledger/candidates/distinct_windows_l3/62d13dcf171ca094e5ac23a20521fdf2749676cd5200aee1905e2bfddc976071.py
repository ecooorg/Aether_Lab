def distinct_windows_l3(values):
    """Number of runs of 6 consecutive values that are all different; 0 if the list has fewer than 6 values."""
    if len(values) < 6:
        return 0
    count = 0
    i = 0
    limit = len(values) - 5
    while i < limit:
        a = values[i]
        b = values[i+1]
        c = values[i+2]
        d = values[i+3]
        e = values[i+4]
        f = values[i+5]
        if a != b and a != c and a != d and a != e and a != f:
            if b != c and b != d and b != e and b != f:
                if c != d and c != e and c != f:
                    if d != e and d != f:
                        if e != f:
                            count += 1
        i += 1
    return count
