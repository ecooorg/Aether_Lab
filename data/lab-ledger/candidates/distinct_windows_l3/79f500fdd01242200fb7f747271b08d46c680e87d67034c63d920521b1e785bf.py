def distinct_windows_l3(values):
    """Number of runs of 6 consecutive values that are all different; 0 if the list has fewer than 6 values."""
    if len(values) < 6:
        return 0
    total = 0
    for i in range(len(values) - 5):
        w = values[i : i + 6]
        is_distinct = True
        for j in range(6):
            for k in range(j + 1, 6):
                if w[j] == w[k]:
                    is_distinct = False
        if is_distinct:
            total += 1
    return total
