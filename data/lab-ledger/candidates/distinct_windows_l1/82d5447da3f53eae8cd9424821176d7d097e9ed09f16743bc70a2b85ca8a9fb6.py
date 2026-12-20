def distinct_windows_l1(values):
    """Number of runs of 3 consecutive values that are all different; 0 if the list has fewer than 3 values."""
    if len(values) < 3:
        return 0
    count = 0
    for i in range(len(values) - 2):
        a = values[i]
        b = values[i + 1]
        c = values[i + 2]
        if a != b and b != c and a != c:
            count += 1
    return count
