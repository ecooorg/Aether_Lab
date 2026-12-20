def distinct_windows_l1(values):
    """Number of runs of 3 consecutive values that are all different; 0 if the list has fewer than 3 values."""
    count = 0
    i = 0
    n = len(values) - 2
    while i < n:
        a = values[i]
        b = values[i + 1]
        c = values[i + 2]
        if a != b and b != c and a != c:
            count += 1
        i += 1
    return count
