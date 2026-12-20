def distinct_windows_l3(values):
    """Number of runs of 6 consecutive values that are all different; 0 if the list has fewer than 6 values."""
    if len(values) < 6:
        return 0
    count = 0
    i = 0
    limit = len(values) - 5
    while i < limit:
        a = values[i]
        b = values[i + 1]
        c = values[i + 2]
        d = values[i + 3]
        e = values[i + 4]
        f = values[i + 5]
        if a != b:
            if a != c:
                if a != d:
                    if a != e:
                        if a != f:
                            if b != c:
                                if b != d:
                                    if b != e:
                                        if b != f:
                                            if c != d:
                                                if c != e:
                                                    if c != f:
                                                        if d != e:
                                                            if d != f:
                                                                if e != f:
                                                                    count += 1
        i += 1
    return count
