def distinct_windows_l2(values):
    """Number of runs of 4 consecutive values that are all different; 0 if the list has fewer than 4 values."""
    count = 0
    i = 0
    while i < len(values) - 3:
        a, b, c, d = values[i], values[i+1], values[i+2], values[i+3]
        if a != b and a != c and a != d and b != c and b != d and c != d:
            count += 1
        i += 1
    return count
