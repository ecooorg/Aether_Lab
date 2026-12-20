def distinct_windows_l3(values):
    """Number of runs of 6 consecutive values that are all different; 0 if the list has fewer than 6 values."""
    if len(values) < 6:
        return 0
    count = 0
    for i in range(len(values) - 5):
        s = set()
        for j in range(i, i + 6):
            s.add(values[j])
        if len(s) == 6:
            count += 1
    return count
