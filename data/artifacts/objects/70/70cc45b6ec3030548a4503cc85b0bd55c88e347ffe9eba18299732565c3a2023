def distinct_windows_l3(values):
    """Number of runs of 6 consecutive values that are all different; 0 if the list has fewer than 6 values."""
    if len(values) < 6:
        return 0
    count = 0
    for i in range(len(values) - 5):
        is_distinct = True
        window = values[i:i+6]
        seen = []
        for x in window:
            if x in seen:
                is_distinct = False
                break
            seen.append(x)
        if is_distinct:
            count += 1
    return count
