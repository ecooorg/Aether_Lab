def distinct_windows_l2(values):
    """Number of runs of 4 consecutive values that are all different; 0 if the list has fewer than 4 values."""
    count = 0
    for i in range(len(values) - 3):
        a = values[i]
        b = values[i + 1]
        c = values[i + 2]
        d = values[i + 3]
        if a != b and a != c and a != d and b != c and b != d and c != d:
            count += 1
    return count
